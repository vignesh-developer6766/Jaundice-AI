"""Health check router for unified /api/v1/health endpoint (Phase 11)."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from backend.app.api.analytics import get_analytics_service
from backend.app.core.config import AppSettings
from backend.app.schemas.prediction_schema import V1HealthResponse
from backend.app.services.analytics_service import PublicHealthAnalyticsService
from backend.app.services.model_loader import ModelRegistry, get_model_registry

router = APIRouter(prefix="/api/v1", tags=["Health"])


@router.get("/health", response_model=V1HealthResponse)
def v1_health_check(
    registry: ModelRegistry = Depends(get_model_registry),
    analytics: PublicHealthAnalyticsService = Depends(get_analytics_service),
) -> V1HealthResponse:
    """Return status of baseline model, research ensemble models, SHAP, and WHO analytics."""
    settings = AppSettings()
    research_status = registry.research_model_status()
    analytics_status = analytics.data_status()
    is_healthy = (
        research_status.get(registry.selected_model_key, False)
        and bool(analytics_status.get("available"))
    )

    return V1HealthResponse(
        status="Healthy" if is_healthy else "Degraded",
        application=settings.app_name,
        api_version=settings.app_version,
        baseline_model_loaded=registry.baseline_model is not None,
        research_models_loaded=research_status,
        selected_model_key=registry.selected_model_key,
        model_version=registry.model_version(),
        shap_ready=registry.shap_ready(),
        analytics_data_available=bool(analytics_status.get("available")),
        analytics_source=(
            str(analytics_status["source"]) if analytics_status.get("source") else None
        ),
    )
