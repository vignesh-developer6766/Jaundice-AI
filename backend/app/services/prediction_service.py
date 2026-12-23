"""Prediction service for research models (POST /api/v1/predict) in Phase 11."""

from __future__ import annotations

from datetime import datetime, timezone
import logging
import time

from backend.app.schemas.patient_schema import ModelKey, PatientInput
from backend.app.schemas.prediction_schema import ModelMetricsResponse, V1PredictionResponse
from backend.app.services.model_loader import ModelRegistry
from backend.app.services.monitoring_service import monitoring_service

logger = logging.getLogger("jaundice_ai.prediction")

PREDICTION_DISCLAIMER = (
    "For educational and research purposes only. This experimental ILPD classification is not "
    "a medical diagnosis, does not measure clinical jaundice severity, and must not replace a "
    "qualified healthcare professional."
)

PROBABILITY_NOTE = (
    "Model-estimated Selector-1 class probability from experimental ILPD training data, not "
    "clinical certainty or validated mortality probability."
)

BAND_METHODOLOGY_NOTE = (
    "Experimental research partition over uncalibrated ILPD Selector-1 probability "
    "(Low < 0.40, Moderate 0.40–0.69, High >= 0.70). Does NOT indicate clinical jaundice "
    "severity or individual patient mortality risk."
)


def classify_experimental_band(
    class_1_prob: float,
    low_moderate: float = 0.4,
    moderate_high: float = 0.7,
) -> str:
    """Assign transparent experimental probability band without clinical severity claims."""
    if class_1_prob < low_moderate:
        return f"Low Experimental Probability Band (< {low_moderate:.3f})"
    if class_1_prob < moderate_high:
        return (
            f"Moderate Experimental Probability Band "
            f"({low_moderate:.3f}–<{moderate_high:.3f})"
        )
    return f"High Experimental Probability Band (>= {moderate_high:.3f})"


class ModelUnavailableError(RuntimeError):
    """Raised when the requested ML pipeline or metadata is not loaded."""


class PredictionService:
    """Executes validated 10-feature ILPD inference without storing or logging PHI."""

    def __init__(self, registry: ModelRegistry) -> None:
        self.registry = registry

    def predict(
        self,
        patient: PatientInput,
        model_key: ModelKey | None = None,
    ) -> V1PredictionResponse:
        """Run verified pipeline inference and return class, probability, and exact inputs."""
        started = time.perf_counter()
        model_key = model_key or self.registry.selected_model_key
        pipeline = self.registry.get_model(model_key)
        if pipeline is None:
            monitoring_service.record_error()
            raise ModelUnavailableError(
                f"Requested ML model '{model_key}' is currently unavailable."
            )

        patient_df = patient.to_ilpd_dataframe()
        class_1_idx = list(pipeline.classes_).index(1)
        class_1_prob = float(pipeline.predict_proba(patient_df)[0, class_1_idx])
        thresholds = self.registry.get_thresholds(model_key)
        binary_pred = int(class_1_prob >= thresholds["decision"])
        low_cut = thresholds["low_moderate"]
        high_cut = thresholds["moderate_high"]

        if binary_pred == 1:
            predicted_class = 1
            class_label = "Liver Disease Class (Selector 1)"
        else:
            predicted_class = 2
            class_label = "Non-Liver-Disease Class (Selector 2)"

        elapsed_ms = (time.perf_counter() - started) * 1000.0
        monitoring_service.record_prediction(model_key, elapsed_ms)

        return V1PredictionResponse(
            project="Jaundice AI",
            predicted_class=predicted_class,
            class_label=class_label,
            class_1_probability=round(class_1_prob, 4),
            probability_note=PROBABILITY_NOTE,
            experimental_risk_band=classify_experimental_band(
                class_1_prob,
                low_moderate=low_cut,
                moderate_high=high_cut,
            ),
            band_methodology_note=(
                f"{self.registry.threshold_method(model_key)} Current bands: Low < "
                f"{low_cut:.3f}, Moderate {low_cut:.3f}–<{high_cut:.3f}, High >= "
                f"{high_cut:.3f}. These are not clinical severity or mortality categories."
            ),
            model_key=model_key,
            model_version=self.registry.model_version(),
            prediction_timestamp=datetime.now(timezone.utc).isoformat(),
            submitted_inputs=patient.to_ilpd_dict(),
            disclaimer=PREDICTION_DISCLAIMER,
        )

    def get_model_metrics(self) -> ModelMetricsResponse:
        """Return saved CV and held-out test metrics from Phase 7 artifacts."""
        meta = self.registry.model_metadata
        if meta is None:
            raise ModelUnavailableError("Model evaluation metadata is currently unavailable.")

        paper_audit = None
        if self.registry.evaluation_results:
            paper_audit = self.registry.evaluation_results.get("paper_confusion_matrix_audit")

        return ModelMetricsResponse(
            project=str(meta.get("project", "Jaundice AI")),
            model_version=str(meta.get("model_version", "2.0.0-hybrid-research")),
            dataset=str(meta.get("dataset", "Indian Liver Patient Dataset (UCI ID: 225)")),
            feature_columns=list(meta.get("feature_columns", [])),
            class_mapping=dict(meta.get("class_mapping", {})),
            ensemble_weights=dict(meta.get("ensemble_weights", {})),
            cv_metrics_ensemble=dict(meta.get("cv_metrics_ensemble", {})),
            test_comparison=list(meta.get("test_comparison", [])),
            paper_discrepancy_audit=paper_audit,
        )
