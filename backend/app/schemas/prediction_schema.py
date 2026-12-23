"""Pydantic response schemas for Phase 11 health, prediction, metrics, and SHAP routes."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class V1HealthResponse(BaseModel):
    """Unified readiness payload for GET /api/v1/health."""

    status: str
    application: str
    api_version: str
    baseline_model_loaded: bool
    research_models_loaded: dict[str, bool]
    selected_model_key: str | None = None
    model_version: str
    shap_ready: bool
    analytics_data_available: bool
    analytics_source: str | None = None


class V1PredictionResponse(BaseModel):
    """Research prediction payload for POST /api/v1/predict."""

    project: str
    predicted_class: int = Field(..., description="ILPD Selector class: 1 or 2.")
    class_label: str
    class_1_probability: float = Field(
        ...,
        ge=0.0,
        le=1.0,
        description="Model-estimated Selector 1 probability, not medical certainty.",
    )
    probability_note: str
    experimental_risk_band: str = Field(
        ...,
        description="Training-only out-of-fold probability band; NOT clinical severity.",
    )
    band_methodology_note: str
    model_key: str
    model_version: str
    prediction_timestamp: str
    submitted_inputs: dict[str, int | float | str]
    disclaimer: str


class ModelStatusResponse(BaseModel):
    """Runtime operational monitoring payload for GET /api/v1/models/status."""

    status: str
    active_model_version: str
    loaded_models: dict[str, bool]
    baseline_model_loaded: bool
    shap_ready: bool
    database_connected: bool
    registered_model_rows: int
    total_predictions: int
    total_errors: int
    avg_response_time_ms: float
    predictions_by_model: dict[str, int]
    last_prediction_utc: str | None = None
    drift_monitoring_status: str


class ShapContributionItem(BaseModel):
    """Ranked individual feature Shapley contribution."""

    feature: str
    value: int | float | str | None
    shap_value: float
    abs_shap: float
    direction: str
    rank: int


class V1ExplainResponse(BaseModel):
    """Individual SHAP explanation payload for POST /api/v1/explain."""

    project: str
    predicted_class: int
    class_label: str
    class_1_probability: float
    base_value: float
    reconstructed_probability: float
    additivity_error: float
    feature_names: list[str]
    shap_values: dict[str, float]
    feature_contributions: list[ShapContributionItem]
    positive_contributions: list[ShapContributionItem]
    negative_contributions: list[ShapContributionItem]
    explanation_metadata: dict[str, Any]
    disclaimer: str


class GlobalShapFeatureItem(BaseModel):
    """Global mean |SHAP| ranking entry across held-out ILPD test rows."""

    feature: str
    mean_abs_shap: float
    mean_signed_shap: float
    rank: int


class V1GlobalExplainResponse(BaseModel):
    """Global SHAP summary payload for GET /api/v1/explain/global."""

    explainer_method: str
    background_samples: int
    evaluated_samples: int
    base_value: float
    max_additivity_error: float
    global_feature_importance: list[GlobalShapFeatureItem]
    transformed_feature_names: list[str]
    disclaimer: str


class ModelMetricsResponse(BaseModel):
    """Verified CV and held-out test metrics loaded from model_metadata.json."""

    project: str
    model_version: str
    dataset: str
    feature_columns: list[str]
    class_mapping: dict[str, str]
    ensemble_weights: dict[str, float]
    cv_metrics_ensemble: dict[str, Any]
    test_comparison: list[dict[str, Any]]
    paper_discrepancy_audit: dict[str, Any] | None = None
