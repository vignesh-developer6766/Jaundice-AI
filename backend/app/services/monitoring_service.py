"""Thread-safe model runtime monitoring counters (without storing PHI or fabricating drift)."""

from __future__ import annotations

from datetime import datetime, timezone
import threading
from typing import Any

from backend.app.services.model_loader import ModelRegistry


class MonitoringService:
    """Tracks operational prediction counts, errors, and average latency in memory."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._prediction_count = 0
        self._error_count = 0
        self._total_latency_ms = 0.0
        self._predictions_by_model: dict[str, int] = {}
        self._last_prediction_utc: str | None = None

    def record_prediction(self, model_key: str, latency_ms: float) -> None:
        with self._lock:
            self._prediction_count += 1
            self._total_latency_ms += max(0.0, latency_ms)
            self._predictions_by_model[model_key] = (
                self._predictions_by_model.get(model_key, 0) + 1
            )
            self._last_prediction_utc = datetime.now(timezone.utc).isoformat()

    def record_error(self) -> None:
        with self._lock:
            self._error_count += 1

    def reset(self) -> None:
        with self._lock:
            self._prediction_count = 0
            self._error_count = 0
            self._total_latency_ms = 0.0
            self._predictions_by_model.clear()
            self._last_prediction_utc = None

    def snapshot(
        self,
        *,
        registry: ModelRegistry,
        database_connected: bool,
        registered_model_rows: int,
    ) -> dict[str, Any]:
        with self._lock:
            avg_ms = (
                round(self._total_latency_ms / self._prediction_count, 2)
                if self._prediction_count > 0
                else 0.0
            )
            return {
                "status": (
                    "Operational"
                    if registry.get_model(registry.selected_model_key) is not None
                    else "Degraded"
                ),
                "active_model_version": registry.model_version(),
                "loaded_models": registry.research_model_status(),
                "baseline_model_loaded": registry.baseline_model is not None,
                "shap_ready": registry.shap_ready(),
                "database_connected": database_connected,
                "registered_model_rows": registered_model_rows,
                "total_predictions": self._prediction_count,
                "total_errors": self._error_count,
                "avg_response_time_ms": avg_ms,
                "predictions_by_model": dict(self._predictions_by_model),
                "last_prediction_utc": self._last_prediction_utc,
                "drift_monitoring_status": (
                    "Not clinically active — longitudinal labeled outcome cohorts are required "
                    "before statistical data or concept drift monitoring can be claimed."
                ),
            }


monitoring_service = MonitoringService()
