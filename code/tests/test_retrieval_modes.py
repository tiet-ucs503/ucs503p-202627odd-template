import pytest

from common.schemas import Chunk
from ingestion.chunking import chunk_text
from ingestion.embedding_index import EmbeddingIndex


def test_chunks_have_repeatable_ids_for_index_upserts():
    text = "Section 1. The supplier shall maintain accurate audit records."
    first = chunk_text(text, "contract-a")
    second = chunk_text(text, "contract-a")
    assert [chunk.chunk_id for chunk in first] == [chunk.chunk_id for chunk in second]


def test_bm25_mode_is_available_without_embedding_dependencies(monkeypatch):
    import ingestion.embedding_index as module

    monkeypatch.setattr(module, "USE_LOCAL_EMBEDDINGS", "false")
    chunks = [
        Chunk(chunk_id="a", contract_id="c", text="Governing law is Delaware.", start_offset=0, end_offset=27),
        Chunk(chunk_id="b", contract_id="c", text="Invoices are due in thirty days.", start_offset=28, end_offset=60),
    ]
    index = EmbeddingIndex()
    index.build_index(chunks)
    assert index.query("governing law Delaware", mode="bm25")[0][0].chunk_id == "a"
    with pytest.raises(RuntimeError, match="requires the configured local embedding model"):
        index.query("governing law Delaware", mode="semantic")


def test_invalid_retrieval_mode_is_rejected():
    index = EmbeddingIndex()
    with pytest.raises(ValueError, match="mode must"):
        index.query("query", mode="fuzzy")


def test_chroma_hybrid_candidates_are_fused_with_bm25(monkeypatch):
    import numpy as np
    import ingestion.embedding_index as module

    monkeypatch.setattr(module, "USE_LOCAL_EMBEDDINGS", "false")
    chunks = [
        Chunk(chunk_id="dense", contract_id="c", text="The Delaware law governs.", start_offset=0, end_offset=25),
        Chunk(chunk_id="lexical", contract_id="c", text="Delaware applicable Delaware jurisdiction.", start_offset=30, end_offset=70),
    ]
    index = EmbeddingIndex()
    index.build_index(chunks)

    class FakeModel:
        def encode(self, texts, normalize_embeddings=True):
            return np.asarray([[1.0, 0.0] for _ in texts], dtype="float32")

    class FakeCollection:
        def query(self, *, query_embeddings, n_results, include):
            assert include == ["distances"]
            return {"ids": [["dense", "lexical"]], "distances": [[0.1, 0.9]]}

    index.model = FakeModel()
    index.vectors = np.asarray([[1.0, 0.0], [0.0, 1.0]], dtype="float32")
    index.collection = FakeCollection()
    result = index.query("Delaware law", top_k=2, mode="hybrid")

    assert [chunk.chunk_id for chunk, _ in result] == ["dense", "lexical"]
    assert result[0][1] > result[1][1]


def test_chroma_semantic_candidates_are_ranked_by_dense_score(monkeypatch):
    import numpy as np
    import ingestion.embedding_index as module

    monkeypatch.setattr(module, "USE_LOCAL_EMBEDDINGS", "false")
    chunks = [
        Chunk(chunk_id="dense", contract_id="c", text="The Delaware law governs.", start_offset=0, end_offset=25),
        Chunk(chunk_id="lexical", contract_id="c", text="Delaware applicable Delaware jurisdiction.", start_offset=30, end_offset=70),
    ]
    index = EmbeddingIndex()
    index.build_index(chunks)

    class FakeModel:
        def encode(self, texts, normalize_embeddings=True):
            return np.asarray([[1.0, 0.0] for _ in texts], dtype="float32")

    class FakeCollection:
        def query(self, *, query_embeddings, n_results, include):
            assert include == ["distances"]
            return {"ids": [["dense", "lexical"]], "distances": [[0.1, 0.9]]}

    index.model = FakeModel()
    index.vectors = np.asarray([[1.0, 0.0], [0.0, 1.0]], dtype="float32")
    index.collection = FakeCollection()
    result = index.query("Delaware law", top_k=2, mode="semantic")

    assert [chunk.chunk_id for chunk, _ in result] == ["dense", "lexical"]
    assert result[0][1] > result[1][1]


def test_pipeline_reports_bm25_when_local_embeddings_are_disabled(monkeypatch):
    import ingestion.embedding_index as embedding_module
    from common.schemas import PlaybookClause
    from ingestion.retrieval import retrieve_all_clauses

    monkeypatch.setattr(embedding_module, "USE_LOCAL_EMBEDDINGS", "false")
    clause = PlaybookClause(
        clause_type="Governing Law", query_text="governing law Delaware",
        standard_position="The agreement is governed by Delaware law.",
    )
    result = retrieve_all_clauses("The agreement is governed by Delaware law.", "contract", [clause])[0]
    assert result.retrieval_mode == "bm25"


def test_explicit_semantic_setting_overrides_environment_default(monkeypatch):
    import numpy as np
    import ingestion.embedding_index as module
    from common.schemas import PlaybookClause
    from ingestion.retrieval import retrieve_all_clauses

    monkeypatch.setattr(module, "USE_LOCAL_EMBEDDINGS", "false")

    class FakeModel:
        def encode(self, texts, normalize_embeddings=True):
            return np.asarray([[1.0, 0.0] for _ in texts], dtype="float32")

    monkeypatch.setattr(module, "_load_embedding_model", lambda _name: FakeModel())
    clause = PlaybookClause(
        clause_type="Governing Law", query_text="governing law Delaware",
        standard_position="The agreement is governed by Delaware law.",
    )
    result = retrieve_all_clauses(
        "The agreement is governed by Delaware law.", "contract", [clause],
        use_local_embeddings=True,
    )[0]
    assert result.retrieval_mode == "hybrid"
