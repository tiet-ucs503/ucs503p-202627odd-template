"""Retrieval adapter consumed by comparison; scores are normalized to [0, 1]."""
from typing import List
from common.schemas import PlaybookClause, RetrievalResult
from common.config import RETRIEVAL_TOP_K
from ingestion.chunking import chunk_text
from ingestion.embedding_index import EmbeddingIndex


def retrieve_all_clauses(contract_text: str, contract_id: str, playbook: List[PlaybookClause],
                         top_k: int = RETRIEVAL_TOP_K, source_name: str | None = None,
                         mode: str = "hybrid", use_local_embeddings: bool | None = None) -> List[RetrievalResult]:
    if top_k < 1:
        raise ValueError("top_k must be at least 1")
    chunks = chunk_text(contract_text, contract_id, source_name=source_name)
    index = EmbeddingIndex(use_local_embeddings=use_local_embeddings)
    index.build_index(chunks)
    active_mode = "bm25" if mode == "hybrid" and (index.model is None or index.vectors is None) else mode
    results = []
    for clause in playbook:
        query = " ".join(filter(None, [clause.clause_type, clause.query_text, clause.standard_position]))
        ranked = index.query(query, top_k=top_k, mode=mode)
        results.append(RetrievalResult(clause_type=clause.clause_type, contract_id=contract_id,
                                       candidates=[chunk for chunk, _ in ranked],
                                       scores=[score for _, score in ranked],
                                       top_score=ranked[0][1] if ranked else 0.0,
                                       retrieval_mode=active_mode))
    return results
