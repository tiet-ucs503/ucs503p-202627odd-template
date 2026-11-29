"""Stable data contracts passed between ingestion, comparison and reporting."""
from enum import Enum
from typing import List, Optional, Tuple
from pydantic import BaseModel, Field


class Chunk(BaseModel):
    chunk_id: str
    contract_id: str
    text: str
    start_offset: int
    end_offset: int
    source_name: Optional[str] = None
    page_number: Optional[int] = None
    section: Optional[str] = None


class PlaybookClause(BaseModel):
    clause_type: str
    query_text: str
    standard_position: str
    risk_if_deviated: str = "Review against the organization's approved position."
    risk_level: str = "MEDIUM"


class RetrievalResult(BaseModel):
    clause_type: str
    contract_id: str
    candidates: List[Chunk] = Field(default_factory=list)
    top_score: float = 0.0
    scores: List[float] = Field(default_factory=list)
    retrieval_mode: str = "unknown"


class ClauseVerdict(str, Enum):
    MATCH = "MATCH"
    DEVIATION = "DEVIATION"
    MISSING = "MISSING"
    REVIEW_REQUIRED = "REVIEW_REQUIRED"


class ClauseResult(BaseModel):
    clause_type: str
    contract_id: str
    verdict: ClauseVerdict
    explanation: str
    citation_text: Optional[str] = None
    playbook_text: Optional[str] = None
    citation_offset: Optional[Tuple[int, int]] = None
    source_reference: Optional[str] = None
    recommendation: Optional[str] = None
    risk_level: str = "LOW"
    retrieval_score: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    retrieval_mode: str = "unknown"
    analysis_method: str = "unknown"


class ContractReport(BaseModel):
    contract_id: str
    results: List[ClauseResult] = Field(default_factory=list)
    playbook_name: Optional[str] = None
    summary: Optional[str] = None
    overall_status: Optional[str] = None
    created_at: Optional[str] = None

    @property
    def overall_risk(self) -> str:
        levels = {r.risk_level.upper() for r in self.results}
        known = next((level for level in ("CRITICAL", "HIGH", "MEDIUM") if level in levels), None)
        if known:
            return known
        if "UNASSESSED" in levels or any(
            r.verdict in (ClauseVerdict.MISSING, ClauseVerdict.REVIEW_REQUIRED) for r in self.results
        ):
            return "UNASSESSED"
        return "LOW"
