"""SHAP explainability service wrapping ExactExplainer for FastAPI (Phase 11)."""

from __future__ import annotations

import logging

from backend.app.schemas.patient_schema import ILPD_COLUMN_ORDER, PatientInput
from backend.app.schemas.prediction_schema import (
    GlobalShapFeatureItem,
    ShapContributionItem,
    V1ExplainResponse,
    V1GlobalExplainResponse,
)
from backend.app.services.model_loader import ModelRegistry
from backend.app.services.prediction_service import ModelUnavailableError
from ml.src.explain import explain_single_patient

logger = logging.getLogger("jaundice_ai.shap")

SHAP_DISCLAIMER = (
    "SHAP values show how each laboratory value shifted the model's experimental ILPD "
    "Selector-1 probability relative to the training background baseline. Feature "
    "attribution explains model behavior and does not establish medical causation."
)


class ShapExplainabilityService:
    """Computes local patient SHAP explanations and serves verified global summaries."""

    def __init__(self, registry: ModelRegistry) -> None:
        self.registry = registry

    def explain_patient(self, patient: PatientInput) -> V1ExplainResponse:
        """Compute ExactExplainer SHAP contributions for a validated 10-feature input."""
        selected_model = self.registry.get_model()
        background = self.registry.shap_background
        if selected_model is None or background is None:
            raise ModelUnavailableError(
                "SHAP explainer resources are currently unavailable."
            )

        patient_df = patient.to_ilpd_dataframe()
        raw = explain_single_patient(
            patient_df,
            pipeline=selected_model,
            background_transformed=background,
        )

        decision_threshold = self.registry.get_thresholds()["decision"]
        pred_selector = (
            1
            if float(raw["predicted_class_1_probability"]) >= decision_threshold
            else 2
        )
        class_label = (
            "Liver Disease Class (Selector 1)"
            if pred_selector == 1
            else "Non-Liver-Disease Class (Selector 2)"
        )

        contributions = [
            ShapContributionItem(**item) for item in raw["feature_contributions"]
        ]
        pos = [ShapContributionItem(**item) for item in raw["positive_contributions"]]
        neg = [ShapContributionItem(**item) for item in raw["negative_contributions"]]

        shap_by_feature = {
            item.feature: item.shap_value for item in contributions
        }
        ordered_shap = {col: shap_by_feature[col] for col in ILPD_COLUMN_ORDER}

        base_value = float(raw["base_value"])
        shap_sum = round(sum(ordered_shap.values()), 6)
        reconstructed_prob = round(base_value + shap_sum, 6)

        return V1ExplainResponse(
            project="Jaundice AI",
            predicted_class=pred_selector,
            class_label=class_label,
            class_1_probability=float(raw["predicted_class_1_probability"]),
            base_value=base_value,
            reconstructed_probability=reconstructed_prob,
            additivity_error=float(raw["additivity_error"]),
            feature_names=list(ILPD_COLUMN_ORDER),
            shap_values=ordered_shap,
            feature_contributions=contributions,
            positive_contributions=pos,
            negative_contributions=neg,
            explanation_metadata={
                "explainer_method": raw["explainer_method"],
                "target_class_explained": raw["target_class_explained"],
                "target_class_label": raw["target_class_label"],
                "model_version": self.registry.model_version(),
                "background_samples": int(len(background)),
                "transformed_feature_names": raw["transformed_feature_names"],
            },
            disclaimer=SHAP_DISCLAIMER,
        )

    def get_global_summary(self) -> V1GlobalExplainResponse:
        """Return precomputed global SHAP rankings across held-out ILPD test rows."""
        summary = self.registry.shap_global_summary
        if summary is None:
            raise ModelUnavailableError("Global SHAP summary artifact is unavailable.")

        items = [
            GlobalShapFeatureItem(**row)
            for row in summary["global_feature_importance"]
        ]
        return V1GlobalExplainResponse(
            explainer_method=str(summary["explainer_method"]),
            background_samples=int(summary["background_samples"]),
            evaluated_samples=int(summary["evaluated_samples"]),
            base_value=float(summary["base_value"]),
            max_additivity_error=float(summary["max_additivity_error"]),
            global_feature_importance=items,
            transformed_feature_names=list(summary["transformed_feature_names"]),
            disclaimer=SHAP_DISCLAIMER,
        )
