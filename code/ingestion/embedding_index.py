"""Hybrid local index; embeddings are optional and never require a cloud service."""
import math
import logging
import re
from functools import lru_cache
from collections import Counter
from typing import List
from common.schemas import Chunk
from common.config import (EMBEDDING_MODEL, USE_LOCAL_EMBEDDINGS, CHROMA_HOST,
                           CHROMA_PORT, CHROMA_COLLECTION_PREFIX, CHROMA_ALLOWED_HOSTS)

_TOKEN = re.compile(r"[a-z0-9]+(?:['-][a-z0-9]+)*", re.I)
logger = logging.getLogger(__name__)


@lru_cache(maxsize=2)
def _load_embedding_model(model_name: str):
    """Load a local sentence-transformer once per process, not once per contract."""
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer(model_name)


class EmbeddingIndex:
    def __init__(self, use_local_embeddings: bool | None = None):
        self.chunks: List[Chunk] = []
        self.use_local_embeddings = (
            USE_LOCAL_EMBEDDINGS in ("1", "true", "yes")
            if use_local_embeddings is None else bool(use_local_embeddings)
        )
        self.model = None
        self.vectors = None
        self.doc_tokens: List[Counter] = []
        self.idf = {}
        self.collection = None
        self._chunk_by_id = {}

    def build_index(self, chunks: List[Chunk]):
        self.chunks = list(chunks)
        self._chunk_by_id = {chunk.chunk_id: chunk for chunk in self.chunks}
        self.doc_tokens = [Counter(_TOKEN.findall(chunk.text.lower())) for chunk in self.chunks]
        document_frequency = Counter(token for counts in self.doc_tokens for token in counts)
        n_docs = max(len(self.doc_tokens), 1)
        self.idf = {token: math.log(1 + (n_docs - count + 0.5) / (count + 0.5)) for token, count in document_frequency.items()}
        if not self.use_local_embeddings or not chunks:
            return
        try:
            import numpy as np
            self.model = _load_embedding_model(EMBEDDING_MODEL)
            self.vectors = np.asarray(self.model.encode([c.text for c in chunks], normalize_embeddings=True), dtype="float32")
            self._build_vector_collection()
        except Exception as exc:
            logger.warning("Local embedding model '%s' could not be loaded; using BM25 retrieval: %s", EMBEDDING_MODEL, exc)
            self.model = None
            self.vectors = None
            self.collection = None

    def _build_vector_collection(self):
        """Index local embeddings in Chroma; use exact cosine matrix if unavailable."""
        if self.vectors is None or not self.chunks:
            return
        try:
            import chromadb
            import hashlib
            from urllib.parse import urlparse

            if CHROMA_HOST:
                host = urlparse(CHROMA_HOST if "://" in CHROMA_HOST else f"http://{CHROMA_HOST}").hostname
                if host not in {"localhost", "127.0.0.1", "::1", *CHROMA_ALLOWED_HOSTS}:
                    raise ValueError("Chroma host is not loopback or explicitly allow-listed")
                settings = chromadb.config.Settings(anonymized_telemetry=False)
                client = chromadb.HttpClient(host=host, port=CHROMA_PORT, settings=settings)
            else:
                settings = chromadb.config.Settings(anonymized_telemetry=False)
                client = chromadb.EphemeralClient(settings=settings)
            fingerprint = hashlib.sha256(
                (EMBEDDING_MODEL + "\0" + "\0".join(chunk.chunk_id for chunk in self.chunks)).encode("utf-8")
            ).hexdigest()[:20]
            collection_name = f"{CHROMA_COLLECTION_PREFIX}-{fingerprint}"
            self.collection = client.get_or_create_collection(
                name=collection_name,
                metadata={"hnsw:space": "cosine"},
                embedding_function=None,
            )
            self.collection.upsert(
                ids=[chunk.chunk_id for chunk in self.chunks],
                embeddings=self.vectors.tolist(),
                documents=[chunk.text for chunk in self.chunks],
                metadatas=[{
                    "contract_id": chunk.contract_id,
                    "source_name": chunk.source_name or "",
                    "start_offset": chunk.start_offset,
                    "end_offset": chunk.end_offset,
                    "page_number": chunk.page_number or 0,
                    "section": chunk.section or "",
                } for chunk in self.chunks],
            )
        except Exception as exc:
            logger.warning("Chroma vector indexing unavailable; using local exact cosine search: %s", exc)
            self.collection = None

    def query(self, query_text: str, top_k: int = 4, mode: str = "hybrid"):
        if mode not in {"hybrid", "semantic", "bm25"}:
            raise ValueError("mode must be 'hybrid', 'semantic', or 'bm25'")
        if not self.chunks or top_k <= 0:
            return []
        if mode == "semantic" and (self.model is None or self.vectors is None):
            raise RuntimeError("Semantic retrieval requires the configured local embedding model")
        q_tokens = Counter(_TOKEN.findall(query_text.lower()))
        average_length = sum(sum(doc.values()) for doc in self.doc_tokens) / max(len(self.doc_tokens), 1)
        k1, b = 1.5, 0.75
        lexical_scores = []
        for counts in self.doc_tokens:
            doc_length = sum(counts.values())
            score = 0.0
            for term, query_count in q_tokens.items():
                frequency = counts.get(term, 0)
                if frequency:
                    denominator = frequency + k1 * (1 - b + b * doc_length / max(average_length, 1))
                    score += self.idf.get(term, 0.0) * frequency * (k1 + 1) / denominator * query_count
            lexical_scores.append(score)
        bm25_max = max(lexical_scores, default=0.0) or 1.0
        bm25_rank_scores = [score / bm25_max for score in lexical_scores]
        query_terms = max(sum(q_tokens.values()), 1)
        lexical_coverage = [
            sum(weight for term, weight in q_tokens.items() if counts.get(term, 0)) / query_terms
            for counts in self.doc_tokens
        ]
        # Keep confidence tied to how much of the query is evidenced. BM25 improves
        # ordering but cannot make a one-term coincidence look like a confident hit.
        lexical_scores = [coverage * (0.5 + 0.5 * rank_score)
                          for coverage, rank_score in zip(lexical_coverage, bm25_rank_scores)]
        if mode in {"hybrid", "semantic"} and self.model is not None and self.vectors is not None:
            import numpy as np
            vector = np.asarray(self.model.encode([query_text], normalize_embeddings=True)[0], dtype="float32")
            if self.collection is not None:
                result_count = len(self.chunks) if mode == "semantic" else min(len(self.chunks), max(top_k * 4, 12))
                result = self.collection.query(query_embeddings=[vector.tolist()], n_results=result_count,
                                               include=["distances"])
                dense_by_id = {chunk_id: max(0.0, 1.0 - float(distance))
                               for chunk_id, distance in zip(result["ids"][0], result["distances"][0])}
                index_by_id = {chunk.chunk_id: index for index, chunk in enumerate(self.chunks)}
                candidate_ids = {index_by_id[chunk_id] for chunk_id in dense_by_id if chunk_id in index_by_id}
                if mode == "hybrid":
                    lexical_top = sorted(range(len(lexical_scores)), key=lambda item: lexical_scores[item],
                                         reverse=True)[:top_k * 4]
                    candidate_ids.update(index for index in lexical_top if lexical_scores[index] > 0)
                scored = []
                for index, chunk in enumerate(self.chunks):
                    if index not in candidate_ids:
                        continue
                    dense_score = dense_by_id.get(chunk.chunk_id, 0.0)
                    score = dense_score if mode == "semantic" else 0.65 * dense_score + 0.35 * lexical_scores[index]
                    scored.append((index, score))
                ranked = sorted(scored, key=lambda item: item[1], reverse=True)[:top_k]
                return [(self.chunks[index], float(score)) for index, score in ranked if score > 0]
            semantic = self.vectors @ vector
            dense_scores = [max(float(score), 0.0) for score in semantic]
            scores = (dense_scores if mode == "semantic" else
                      [0.65 * dense_scores[i] + 0.35 * lexical_scores[i] for i in range(len(dense_scores))])
        else:
            scores = lexical_scores
        ranked = sorted(enumerate(scores), key=lambda item: item[1], reverse=True)[:top_k]
        return [(self.chunks[i], float(score)) for i, score in ranked if score > 0]
