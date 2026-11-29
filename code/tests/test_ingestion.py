import pytest
from fpdf import FPDF
from common.schemas import PlaybookClause
from ingestion.chunking import chunk_text
from ingestion.loaders import load_synthetic_dataset
from ingestion.retrieval import retrieve_all_clauses
from ingestion.pdf_parser import extract_uploaded_text


def test_uploaded_text_extraction_and_validation():
    assert extract_uploaded_text("terms.TXT", b"  Contract\x00 text  ") == "Contract text"
    with pytest.raises(ValueError, match="Unsupported file type"):
        extract_uploaded_text("terms.docx", b"text")
    with pytest.raises(ValueError, match="empty"):
        extract_uploaded_text("terms.txt", b"")


def test_uploaded_pdf_extraction_and_corrupt_pdf_error():
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("helvetica", size=12)
    pdf.multi_cell(0, 8, "Termination notice is required within thirty days.")
    content = bytes(pdf.output())
    assert "Termination notice" in extract_uploaded_text("agreement.pdf", content)
    with pytest.raises(ValueError, match="Unable to read PDF"):
        extract_uploaded_text("broken.pdf", b"not a PDF")


def test_chunking_preserves_source_and_offsets():
    text = "Section 1. Payment\nThe buyer shall pay within thirty days.\n\nSection 2. Renewal\nRenews annually."
    chunks = chunk_text(text, "agreement", chunk_size_chars=55, overlap_chars=8, source_name="agreement.txt")
    assert chunks
    for chunk in chunks:
        assert text[chunk.start_offset:chunk.end_offset] == chunk.text
        assert chunk.source_name == "agreement.txt"

def test_chunking():
    text = "Hello world. This is a test. We are chunking text."
    chunks = chunk_text(text, "test_1", chunk_size_chars=20, overlap_chars=5)
    assert len(chunks) > 1
    assert chunks[0].contract_id == "test_1"
    assert chunks[0].start_offset == 0
    assert chunks[0].text.startswith("Hello")


def test_short_contract_paragraphs_are_retrievable_as_separate_clauses():
    text = ("Services Agreement.\n\n"
            "Either party may terminate this agreement upon 60 days prior written notice.\n\n"
            "The contract is governed by the laws of New York.")
    chunks = chunk_text(text, "short-contract")
    assert len(chunks) == 3
    assert chunks[1].text == "Either party may terminate this agreement upon 60 days prior written notice."
    assert all(text[chunk.start_offset:chunk.end_offset] == chunk.text for chunk in chunks)


def test_paragraph_chunking_applies_when_short_document_exceeds_one_chunk():
    text = "First provision is clear.\n\nSecond provision is also clear.\n\nThird provision is clear."
    chunks = chunk_text(text, "paragraphs", chunk_size_chars=40, overlap_chars=5)
    assert [chunk.text for chunk in chunks] == [
        "First provision is clear.", "Second provision is also clear.", "Third provision is clear."
    ]

def test_retrieval_hit_rate():
    contracts, playbook, ground_truth = load_synthetic_dataset()
    
    # Just test the first contract
    cid = "contract_01"
    text = contracts[cid]
    gt = ground_truth[cid]
    
    results = retrieve_all_clauses(text, cid, playbook)
    
    for result in results:
        clause_type = result.clause_type
        gt_span = gt[clause_type].get("text_span")
        
        if gt_span:
            # Check if gt_span is in any of the retrieved chunks
            found = any(gt_span in candidate.text for candidate in result.candidates)
            assert found, f"Ground truth span for {clause_type} not found in top-k chunks"


def test_retrieval_keeps_document_identity(monkeypatch):
    import ingestion.embedding_index as embedding_index
    monkeypatch.setattr(embedding_index, "USE_LOCAL_EMBEDDINGS", "false")
    clause = PlaybookClause(clause_type="Termination", query_text="terminate agreement", standard_position="30 days notice")
    result = retrieve_all_clauses("Termination: either party may terminate with 30 days notice.", "contract-x", [clause], source_name="agreement.pdf")[0]
    assert result.candidates
    assert result.candidates[0].source_name == "agreement.pdf"
    assert result.candidates[0].text in "Termination: either party may terminate with 30 days notice."


def test_embedding_model_failure_falls_back_to_bm25(monkeypatch):
    import ingestion.embedding_index as embedding_index
    monkeypatch.setattr(embedding_index, "USE_LOCAL_EMBEDDINGS", "true")
    def fail_model_load(_model_name):
        raise ImportError("simulated missing embedding model")
    monkeypatch.setattr(embedding_index, "_load_embedding_model", fail_model_load)
    chunks = chunk_text("Either party may terminate with 30 days notice.", "contract")
    index = embedding_index.EmbeddingIndex()
    index.build_index(chunks)
    assert index.model is None
    assert index.query("terminate with 30 days notice")
