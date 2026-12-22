"""AI Health Information Assistant endpoints (/api/v1/assistant/*) in Module 9."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from backend.app.core.security import SlidingWindowRateLimiter
from backend.app.schemas.assistant_schema import (
    AssistantChatRequest,
    AssistantChatResponse,
    AssistantStatusResponse,
)
from backend.app.services.assistant_service import HealthAssistantService

router = APIRouter(prefix="/api/v1/assistant", tags=["AI Health Assistant"])

assistant_rate_limiter = SlidingWindowRateLimiter(max_requests=20, window_seconds=60)


@router.get("/status", response_model=AssistantStatusResponse)
def assistant_status() -> AssistantStatusResponse:
    """Report whether an external LLM provider is configured or glossary fallback is active."""
    return HealthAssistantService.status()


@router.post(
    "/chat",
    response_model=AssistantChatResponse,
    dependencies=[Depends(assistant_rate_limiter.dependency("assistant_chat"))],
)
def assistant_chat(payload: AssistantChatRequest) -> AssistantChatResponse:
    """Answer educational liver biomarker & ML questions safely under rate limiting."""
    return HealthAssistantService.respond(payload)
