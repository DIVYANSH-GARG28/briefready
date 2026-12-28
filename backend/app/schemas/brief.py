from typing import Any, Literal, Optional
from pydantic import BaseModel, Field


class BriefCreateRequest(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    domain: str = Field(default="general", max_length=64)
    brief_content: dict[str, Any] = Field(default_factory=dict)
    provenance: Literal["ai_generated", "user_edited", "user_approved"] = "user_edited"


class BriefUpdateRequest(BaseModel):
    title: Optional[str] = Field(default=None, min_length=1, max_length=200)
    domain: Optional[str] = Field(default=None, max_length=64)
    status: Optional[str] = Field(default=None, max_length=32)
    brief_content: Optional[dict[str, Any]] = None
    expected_version: int = Field(ge=1)
    provenance: Literal["user_edited", "user_approved"] = "user_edited"


class BriefResponse(BaseModel):
    id: str
    workspace_id: str
    title: str
    domain: str
    status: str
    version: int
    brief_content: dict[str, Any]
    created_at: str
    updated_at: str


class BriefRevisionResponse(BaseModel):
    id: str
    brief_id: str
    revision_number: int
    snapshot: dict[str, Any]
    changed_fields: list[str]
    provenance: str
    created_by: str
    created_at: str
