"""Model and metadata loading registry for the unified Jaundice AI FastAPI backend (Phase 11)."""

from __future__ import annotations

from functools import lru_cache
import json
import logging
from pathlib import Path
from typing import Any

import joblib
import numpy as np

from backend.app.core.config import AppSettings, ML_ARTIFACTS_DIR

logger = logging.getLogger("jaundice_ai.model_loader")

RESEARCH_MODEL_FILES = {
    "hybrid_ensemble": "hybrid_ensemble_pipeline.pkl",
    "logistic_regression": "logistic_regression_pipeline.pkl",
    "random_forest": "random_forest_pipeline.pkl",
    "xgboost": "xgboost_pipeline.pkl",
    "stacking": "stacking_pipeline.pkl",
}


class ModelRegistry:
    """Loads baseline and research ML pipelines alongside evaluation and SHAP metadata."""

    def __init__(
        self,
        *,
        baseline_model_path: Path | None = None,
        ml_models_dir: Path | None = None,
        ml_artifacts_dir: Path | None = None,
    ) -> None:
        settings = AppSettings()
        self.baseline_model_path = baseline_model_path or settings.baseline_model_path
        self.ml_models_dir = ml_models_dir or settings.ml_models_dir
        self.ml_artifacts_dir = ml_artifacts_dir or ML_ARTIFACTS_DIR

        self.baseline_model: Any | None = self._safe_load_joblib(
            self.baseline_model_path, "baseline_random_forest"
        )
        self.research_models: dict[str, Any | None] = {
            key: self._safe_load_joblib(self.ml_models_dir / filename, key)
            for key, filename in RESEARCH_MODEL_FILES.items()
        }
        self.model_metadata: dict[str, Any] | None = self._safe_load_json(
            self.ml_artifacts_dir / "metadata" / "model_metadata.json"
        )
        self.selected_model_metadata: dict[str, Any] | None = self._safe_load_json(
            self.ml_artifacts_dir / "metadata" / "selected_model.json"
        )
        if self.selected_model_metadata is None and self.model_metadata:
            selected = self.model_metadata.get("selected_model")
            if isinstance(selected, dict):
                self.selected_model_metadata = selected
        requested_model = (
            self.selected_model_metadata.get("model_key")
            if self.selected_model_metadata
            else None
        )
        self.selected_model_key = (
            requested_model
            if requested_model in self.research_models
            else "hybrid_ensemble"
        )
        self.model_cv_reports = {
            key: self._safe_load_json(
                self.ml_artifacts_dir / "metrics" / f"{key}_cv.json"
            )
            for key in RESEARCH_MODEL_FILES
        }
        self.evaluation_results: dict[str, Any] | None = self._safe_load_json(
            self.ml_artifacts_dir / "metrics" / "evaluation_results.json"
        )
        self.shap_global_summary: dict[str, Any] | None = self._safe_load_json(
            self.ml_artifacts_dir / "metadata" / "shap_global_summary.json"
        )
        self.shap_background: np.ndarray | None = self._safe_load_npy(
            self.ml_artifacts_dir / "metadata" / "shap_background.npy"
        )

    @staticmethod
    def _safe_load_joblib(path: Path, label: str) -> Any | None:
        if not path.is_file():
            logger.warning("Model artifact missing for %s.", label)
            return None
        try:
            loaded = joblib.load(path)
            logger.info("Loaded model artifact '%s' successfully.", label)
            return loaded
        except Exception:
            logger.exception("Failed to load model artifact '%s'.", label)
            return None

    @staticmethod
    def _safe_load_json(path: Path) -> dict[str, Any] | None:
        if not path.is_file():
            return None
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            logger.exception("Failed to read JSON metadata artifact.")
            return None

    @staticmethod
    def _safe_load_npy(path: Path) -> np.ndarray | None:
        if not path.is_file():
            return None
        try:
            return np.load(path)
        except Exception:
            logger.exception("Failed to read numpy background artifact.")
            return None

    def get_model(self, model_key: str | None = None) -> Any | None:
        """Return loaded research pipeline for model_key, or None if unavailable."""
        return self.research_models.get(model_key or self.selected_model_key)

    def get_thresholds(self, model_key: str | None = None) -> dict[str, float]:
        """Return OOF-derived thresholds or documented legacy defaults."""
        key = model_key or self.selected_model_key
        report = self.model_cv_reports.get(key) or {}
        thresholds = report.get("thresholds", {})
        if not thresholds and key == self.selected_model_key:
            thresholds = (self.selected_model_metadata or {}).get("thresholds", {})
        bands = thresholds.get("probability_bands", {})
        return {
            "decision": float(thresholds.get("decision", 0.5)),
            "low_moderate": float(bands.get("low_moderate", 0.4)),
            "moderate_high": float(bands.get("moderate_high", 0.7)),
        }

    def threshold_method(self, model_key: str | None = None) -> str:
        """Describe whether thresholds came from OOF reports or legacy defaults."""
        key = model_key or self.selected_model_key
        report = self.model_cv_reports.get(key) or {}
        thresholds = report.get("thresholds")
        if not thresholds and key == self.selected_model_key:
            thresholds = (self.selected_model_metadata or {}).get("thresholds")
        if thresholds:
            return str(
                thresholds.get(
                    "probability_band_selection",
                    "Training-only repeated out-of-fold probability thresholds.",
                )
            )
        return "Legacy fixed experimental bands; retrain the Phase 2 pipeline to replace them."

    def research_model_status(self) -> dict[str, bool]:
        """Boolean load status map for every research model."""
        return {key: pipe is not None for key, pipe in self.research_models.items()}

    def model_version(self) -> str:
        """Return tracked model_version string from model_metadata.json or fallback."""
        if self.model_metadata and "model_version" in self.model_metadata:
            return str(self.model_metadata["model_version"])
        return "2.0.0-hybrid-research"

    def shap_ready(self) -> bool:
        """Return True when the selected pipeline and SHAP background are loaded."""
        return (
            self.research_models.get(self.selected_model_key) is not None
            and self.shap_background is not None
        )


@lru_cache(maxsize=1)
def get_model_registry() -> ModelRegistry:
    """Singleton accessor shared by FastAPI dependencies."""
    return ModelRegistry()
