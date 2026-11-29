"""Clause-aware chunking with stable offsets for audit citations."""
import re
import hashlib
from typing import List
from common.schemas import Chunk
from common.config import CHUNK_SIZE_TOKENS, CHUNK_OVERLAP_RATIO

_HEADING = re.compile(r"(?im)^\s*(?:section\s+)?\d+(?:\.\d+)*[.)]?\s+[^\n]{2,100}$")


def chunk_text(text: str, contract_id: str, chunk_size_chars: int = CHUNK_SIZE_TOKENS * 4,
               overlap_chars: int = int(CHUNK_SIZE_TOKENS * 4 * CHUNK_OVERLAP_RATIO),
               source_name: str | None = None) -> List[Chunk]:
    if not text or not text.strip():
        return []
    if chunk_size_chars < 1 or overlap_chars < 0 or overlap_chars >= chunk_size_chars:
        raise ValueError("chunk_size_chars must be positive and overlap_chars smaller than the chunk size")
    chunks: List[Chunk] = []
    start = 0
    length = len(text)
    # Short contracts often contain several clauses but fit inside one maximum-size
    # window. Keep blank-line-separated clauses independently retrievable in that case.
    paragraphs = list(re.finditer(r"\S.*?(?=\n[ \t]*\n|\Z)", text, re.S))
    if len(paragraphs) > 1 and all(len(match.group(0).strip()) <= chunk_size_chars for match in paragraphs):
        for paragraph in paragraphs:
            raw = paragraph.group(0)
            left = len(raw) - len(raw.lstrip())
            body = raw.strip()
            if not body:
                continue
            actual_start = paragraph.start() + left
            section_match = None
            for match in _HEADING.finditer(body):
                section_match = match.group(0).strip()
            page_match = re.search(r"\[Page\s+(\d+)\]", body)
            if not page_match:
                prior_pages = list(re.finditer(r"\[Page\s+(\d+)\]", text[:actual_start]))
                page_number = int(prior_pages[-1].group(1)) if prior_pages else None
            else:
                page_number = int(page_match.group(1))
            identity = f"{contract_id}\0{actual_start}\0{actual_start + len(body)}\0{body}"
            chunk_id = hashlib.sha256(identity.encode("utf-8")).hexdigest()[:32]
            chunks.append(Chunk(chunk_id=chunk_id, contract_id=contract_id, text=body,
                                start_offset=actual_start, end_offset=actual_start + len(body),
                                source_name=source_name, page_number=page_number, section=section_match))
        return chunks

    while start < length:
        hard_end = min(start + chunk_size_chars, length)
        end = hard_end
        if hard_end < length:
            candidates = [text.rfind(mark, start + chunk_size_chars // 2, hard_end) for mark in ("\n\n", ". ", "; ")]
            natural = max(candidates)
            if natural > start:
                end = natural + (2 if text[natural:natural + 2] in ("\n\n", ". ", "; ") else 1)
        raw = text[start:end]
        left = len(raw) - len(raw.lstrip())
        body = raw.strip()
        if body:
            actual_start = start + left
            section_match = None
            for match in _HEADING.finditer(body):
                section_match = match.group(0).strip()
            page_match = re.search(r"\[Page\s+(\d+)\]", body)
            identity = f"{contract_id}\0{actual_start}\0{actual_start + len(body)}\0{body}"
            chunk_id = hashlib.sha256(identity.encode("utf-8")).hexdigest()[:32]
            chunks.append(Chunk(chunk_id=chunk_id, contract_id=contract_id, text=body,
                                start_offset=actual_start, end_offset=actual_start + len(body),
                                source_name=source_name, page_number=int(page_match.group(1)) if page_match else None,
                                section=section_match))
        if end >= length:
            break
        start = max(start + 1, end - overlap_chars)
    return chunks
