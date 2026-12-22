"""Prediction & model metrics routes for /api/v1/predict and /api/v1/models (Phase 11)."""

from __future__ import annotations

import logging

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from backend.app.database.session import check_db_connectivity, get_db
from backend.app.models.entities import ModelVersion
from backend.app.schemas.patient_schema import ModelKey, PatientInput
from backend.app.schemas.prediction_schema import (
    ModelMetricsResponse,
    ModelStatusResponse,
    V1PredictionResponse,
)
from backend.app.services.model_loader import ModelRegistry, get_model_registry
from backend.app.services.monitoring_service import monitoring_service
from backend.app.services.prediction_service import ModelUnavailableError, PredictionService

logger = logging.getLogger("jaundice_ai.prediction_api")

router = APIRouter(prefix="/api/v1", tags=["Prediction & Models"])


@router.post("/predict", response_model=V1PredictionResponse)
def v1_predict(
    patient: PatientInput,
    model_key: ModelKey = Query(
        default="hybrid_ensemble",
        description="Verified model pipeline: hybrid_ensemble, logistic_regression, random_forest, or xgboost.",
    ),
    registry: ModelRegistry = Depends(get_model_registry),
) -> V1PredictionResponse:
    """Run validated 10-feature ILPD inference using the selected trained pipeline."""
    service = PredictionService(registry)
    try:
        return service.predict(patient, model_key=model_key)
    except ModelUnavailableError as exc:
        logger.warning("Model unavailable during /api/v1/predict: %s", exc)
        raise HTTPException(
            status_code=503,
            detail="Requested ML model pipeline is temporarily unavailable.",
        ) from exc
    except Exception as exc:
        logger.exception("Internal error during /api/v1/predict.")
        raise HTTPException(
            status_code=500,
            detail="An internal error occurred while generating the prediction.",
        ) from exc


@router.get("/models/metrics", response_model=ModelMetricsResponse)
def v1_model_metrics(
    registry: ModelRegistry = Depends(get_model_registry),
) -> ModelMetricsResponse:
    """Return verified CV, test metrics, ensemble weights, and paper discrepancy audit."""
    service = PredictionService(registry)
    try:
        return service.get_model_metrics()
    except ModelUnavailableError as exc:
        logger.warning("Model metadata unavailable: %s", exc)
        raise HTTPException(
            status_code=503,
            detail="Model evaluation metadata is temporarily unavailable.",
        ) from exc
    except Exception as exc:
        logger.exception("Internal error during /api/v1/models/metrics.")
        raise HTTPException(
            status_code=500,
            detail="Unable to retrieve model evaluation metadata.",
        ) from exc


@router.get("/models/status", response_model=ModelStatusResponse)
def v1_model_status(
    registry: ModelRegistry = Depends(get_model_registry),
    db: Session = Depends(get_db),
) -> ModelStatusResponse:
    """Return runtime operational counters, model readiness, and DB connectivity status."""
    db_ok = check_db_connectivity(db)
    reg_rows = 0
    if db_ok:
        try:
            reg_rows = int(db.query(ModelVersion).count())
        except Exception:
            reg_rows = 0

    snap = monitoring_service.snapshot(
        registry=registry,
        database_connected=db_ok,
        registered_model_rows=reg_rows,
    )
    return ModelStatusResponse(**snap)
