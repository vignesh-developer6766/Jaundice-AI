"""SHAP explainability routes for /api/v1/explain endpoints (Phase 11)."""

from __future__ import annotations

import logging

from fastapi import APIRouter, Depends, HTTPException

from backend.app.schemas.patient_schema import PatientInput
from backend.app.schemas.prediction_schema import V1ExplainResponse, V1GlobalExplainResponse
from backend.app.services.model_loader import ModelRegistry, get_model_registry
from backend.app.services.prediction_service import ModelUnavailableError
from backend.app.services.shap_service import ShapExplainabilityService

logger = logging.getLogger("jaundice_ai.explainability_api")

router = APIRouter(prefix="/api/v1", tags=["Explainable AI"])


@router.post("/explain", response_model=V1ExplainResponse)
def v1_explain_patient(
    patient: PatientInput,
    registry: ModelRegistry = Depends(get_model_registry),
) -> V1ExplainResponse:
    """Compute individual ExactExplainer SHAP feature contributions for 10 ILPD inputs."""
    service = ShapExplainabilityService(registry)
    try:
        return service.explain_patient(patient)
    except ModelUnavailableError as exc:
        logger.warning("SHAP resources unavailable during /api/v1/explain: %s", exc)
        raise HTTPException(
            status_code=503,
            detail="SHAP explainability resources are temporarily unavailable.",
        ) from exc
    except Exception as exc:
        logger.exception("Internal error during /api/v1/explain.")
        raise HTTPException(
            status_code=500,
            detail="An internal error occurred while computing SHAP explanations.",
        ) from exc


@router.get("/explain/global", response_model=V1GlobalExplainResponse)
def v1_explain_global(
    registry: ModelRegistry = Depends(get_model_registry),
) -> V1GlobalExplainResponse:
    """Return global mean(|SHAP|) feature rankings across the held-out ILPD test set."""
    service = ShapExplainabilityService(registry)
    try:
        return service.get_global_summary()
    except ModelUnavailableError as exc:
        logger.warning("Global SHAP summary unavailable: %s", exc)
        raise HTTPException(
            status_code=503,
            detail="Global SHAP summary is temporarily unavailable.",
        ) from exc
    except Exception as exc:
        logger.exception("Internal error during /api/v1/explain/global.")
        raise HTTPException(
            status_code=500,
            detail="Unable to retrieve global SHAP summary.",
        ) from exc
