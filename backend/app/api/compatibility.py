"""Unversioned API aliases for the clinical screening and mortality dashboard."""

from __future__ import annotations

import logging

from fastapi import APIRouter, Depends, HTTPException, Query

from backend.app.api.analytics import get_analytics_service
from backend.app.core.config import AppSettings
from backend.app.schemas.analytics_schema import CountryAnalyticsResponse, MortalityResponse
from backend.app.schemas.patient_schema import PatientInput
from backend.app.services.analytics_service import (
    AnalyticsDataUnavailableError,
    AnalyticsNotFoundError,
    AnalyticsValidationError,
    PublicHealthAnalyticsService,
)
from backend.app.services.model_loader import ModelRegistry, get_model_registry
from backend.app.services.prediction_service import (
    ModelUnavailableError,
    PredictionService,
)

logger = logging.getLogger("jaundice_ai.compatibility_api")
router = APIRouter(tags=["Blueprint API"])


@router.get("/health")
def health(
    registry: ModelRegistry = Depends(get_model_registry),
    service: PublicHealthAnalyticsService = Depends(get_analytics_service),
) -> dict[str, object]:
    """Provide the concise unversioned health probe expected by deployment platforms."""
    data_status = service.data_status()
    model_loaded = registry.get_model() is not None
    return {
        "status": "Healthy" if model_loaded and data_status["available"] else "Degraded",
        "application": AppSettings().app_name,
        "model_loaded": model_loaded,
        "model_key": registry.selected_model_key,
        "analytics_data_available": bool(data_status["available"]),
    }


@router.get("/model-info")
def model_info(
    registry: ModelRegistry = Depends(get_model_registry),
) -> dict[str, object]:
    """Return the active model, its CV-derived threshold, provenance, and metrics."""
    model_key = registry.selected_model_key
    model_report = registry.model_cv_reports.get(model_key) or {}
    metadata = registry.model_metadata or {}
    selected = registry.selected_model_metadata or metadata.get("selected_model", {})
    test_metrics = next(
        (
            row
            for row in metadata.get("test_comparison", [])
            if row.get("model_key") == model_key
        ),
        None,
    )
    return {
        "model_key": model_key,
        "model_version": registry.model_version(),
        "loaded": registry.get_model(model_key) is not None,
        "dataset": metadata.get("dataset", "Indian Liver Patient Dataset (UCI ID: 225)"),
        "selected_by": selected.get("selection_metric", "legacy default: hybrid ensemble"),
        "selected_without_using_test_set": selected.get(
            "selected_without_using_test_set", False
        ),
        "thresholds": registry.get_thresholds(model_key),
        "cv_metrics": model_report.get("cv_metrics", {}),
        "test_metrics": test_metrics,
        "class_mapping": metadata.get("class_mapping", {}),
        "disclaimer": (
            "Experimental ILPD Selector classification only. Not a diagnosis, jaundice "
            "severity measurement, or mortality prediction."
        ),
    }


@router.post("/predict")
def predict_risk(
    patient: PatientInput,
    registry: ModelRegistry = Depends(get_model_registry),
) -> dict[str, object]:
    """Return a screening probability and experimental band using the selected pipeline."""
    try:
        result = PredictionService(registry).predict(patient)
    except ModelUnavailableError as exc:
        logger.warning("Selected model unavailable for /predict: %s", exc)
        raise HTTPException(
            status_code=503,
            detail="The selected screening model is temporarily unavailable.",
        ) from exc
    except Exception as exc:
        logger.exception("Unexpected error during /predict.")
        raise HTTPException(
            status_code=500,
            detail="An internal error occurred while generating the screening result.",
        ) from exc
    return {
        **result.model_dump(),
        "prediction": result.predicted_class,
        "result": result.class_label,
        "message": result.disclaimer,
    }


def _translate_analytics_error(exc: Exception) -> HTTPException:
    if isinstance(exc, AnalyticsValidationError):
        return HTTPException(status_code=422, detail=str(exc))
    if isinstance(exc, AnalyticsNotFoundError):
        return HTTPException(status_code=404, detail=str(exc))
    if isinstance(exc, AnalyticsDataUnavailableError):
        logger.warning("Mortality data unavailable: %s", exc)
        return HTTPException(
            status_code=503,
            detail="Public-health mortality data is temporarily unavailable.",
        )
    logger.exception("Unexpected error in blueprint analytics endpoint.")
    return HTTPException(
        status_code=500,
        detail="Unable to retrieve public-health mortality data.",
    )


@router.get("/countries", response_model=CountryAnalyticsResponse)
def countries(
    country: str | None = Query(default=None, description="Country name or ISO-3 code."),
    year: int = Query(default=2019, description="Cirrhosis country ranking year (2019)."),
    age_group: str = Query(default="All ages"),
    sex: str = Query(default="Both Sexes"),
    service: PublicHealthAnalyticsService = Depends(get_analytics_service),
) -> CountryAnalyticsResponse:
    """Return WHO 2019 cirrhosis rates with optional sex, age, and country filters."""
    if year != 2019:
        raise HTTPException(
            status_code=422,
            detail="The country-ranking endpoint contains cirrhosis observations for 2019 only.",
        )
    try:
        return service.get_countries(
            sex=sex,
            age_group=age_group,
            search=country,
            limit=250,
        )
    except Exception as exc:
        raise _translate_analytics_error(exc) from exc


@router.get("/mortality", response_model=MortalityResponse)
def mortality(
    country: str | None = Query(default=None, description="Optional ISO-3 country code."),
    year: int = Query(default=2019, ge=2000, le=2024),
    age_group: str = Query(default="All ages"),
    sex: str = Query(default="Both Sexes"),
    service: PublicHealthAnalyticsService = Depends(get_analytics_service),
) -> MortalityResponse:
    """Return source-separated mortality observations; unsupported strata stay unavailable."""
    try:
        return service.get_mortality_records(
            country=country,
            year=year,
            age_group=age_group,
            sex=sex,
        )
    except Exception as exc:
        raise _translate_analytics_error(exc) from exc
