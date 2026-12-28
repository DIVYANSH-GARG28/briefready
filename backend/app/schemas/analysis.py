from typing import Literal, Optional
from pydantic import BaseModel, Field

Classification = Literal["confirmed", "unclear", "missing", "excluded"]
RequirementCategory = Literal[
    "deliverables",
    "features",
    "constraints",
    "timeline",
    "responsibilities",
    "budget",
    "acceptance_criteria",
]
QuestionPriority = Literal["P0", "P1", "P2"]
ProcessingStatus = Literal["pending", "processing", "completed", "failed"]
Provenance = Literal["ai_generated", "user_edited", "user_approved"]


class ContradictionFlag(BaseModel):
    id: str
    requirement_a_id: str
    requirement_b_id: str
    summary: str
    quote_a: str
    quote_b: str


class EvidenceSpan(BaseModel):
    source_id: str = "primary"
    start_offset: int = Field(ge=0)
    end_offset: int = Field(gt=0)
    exact_quote: str = Field(min_length=1)
    is_ambiguous: bool = False
    match_count: int = Field(default=1, ge=1)


class RequirementItem(BaseModel):
    id: str
    title: str
    description: str
    category: RequirementCategory
    classification: Classification
    evidence: list[EvidenceSpan] = Field(default_factory=list)
    validation_status: Literal["verified", "ambiguous", "missing_no_quote", "rejected"]
    provenance: Provenance = "ai_generated"
    notes: Optional[str] = None


class ClientQuestion(BaseModel):
    id: str
    question: str
    why_it_matters: str
    priority: QuestionPriority
    linked_requirement_id: Optional[str] = None


class AnalysisRequest(BaseModel):
    source_text: str = Field(min_length=10, max_length=15000)
    idempotency_key: Optional[str] = Field(default=None, max_length=128)


class AnalysisResponse(BaseModel):
    analysis_id: str
    processing_status: ProcessingStatus
    domain: str
    source_hash: str
    source_text: str
    requirements: list[RequirementItem]
    questions: list[ClientQuestion]
    contradictions: list[ContradictionFlag] = Field(default_factory=list)
    is_guest: bool = True
    error_message: Optional[str] = None
