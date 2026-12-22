"""Pydantic schemas for Module 9 Educational AI Health Information Assistant."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class AssistantChatRequest(BaseModel):
    """Validated user question for POST /api/v1/assistant/chat."""

    model_config = ConfigDict(str_strip_whitespace=True)

    message: str = Field(..., min_length=2, max_length=800)
    include_session_context: bool = False
    session_summary: str | None = Field(
        default=None,
        max_length=400,
        description="Optional non-PII prediction summary (never pass real patient names).",
    )


class AssistantChatResponse(BaseModel):
    """Response returned by the AI Health Assistant with safety metadata."""

    reply: str
    mode: str
    llm_configured: bool
    provider: str
    safety_refusal: bool
    matched_topics: list[str]
    disclaimer: str


class AssistantStatusResponse(BaseModel):
    """Configuration readiness payload for GET /api/v1/assistant/status."""

    llm_configured: bool
    provider: str
    supported_topics: list[str]
    disclaimer: str
