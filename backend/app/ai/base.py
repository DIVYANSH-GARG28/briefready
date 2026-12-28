from abc import ABC, abstractmethod
from typing import Optional
from pydantic import BaseModel
from app.schemas.analysis import (
    Classification,
    QuestionPriority,
    RequirementCategory,
)


class RawExtractedItem(BaseModel):
    title: str
    description: str
    category: RequirementCategory
    classification: Classification
    supporting_quotes: list[str]
    is_optional: bool
    is_excluded: bool


class RawQuestionItem(BaseModel):
    question: str
    why_it_matters: str
    priority: QuestionPriority
    linked_title: Optional[str]


class RawExtractionPayload(BaseModel):
    domain: str
    requirements: list[RawExtractedItem]
    questions: list[RawQuestionItem]


class ProviderError(RuntimeError):
    """Consistent error raised when an AI extraction provider fails or returns invalid output."""


class ExtractionProvider(ABC):
    @abstractmethod
    def extract(self, source_text: str) -> RawExtractionPayload:
        """Extract structured requirements and questions from untrusted source_text."""
