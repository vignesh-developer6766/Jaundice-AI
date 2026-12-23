"""Automated Phase 11 tests for unified health endpoints across app.main and backend.app.main."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from app.main import app as root_app
from backend.app.api.analytics import get_analytics_service
from backend.app.main import app as backend_app
from backend.app.schemas.prediction_schema import V1HealthResponse
from backend.app.services.analytics_service import PublicHealthAnalyticsService
from backend.app.services.model_loader import ModelRegistry, get_model_registry


def test_unified_health_ready_on_both_entrypoints():
    for target_app in (root_app, backend_app):
        client = TestClient(target_app)
        res = client.get("/api/v1/health")
        assert res.status_code == 200
        parsed = V1HealthResponse.model_validate(res.json())
        assert parsed.status == "Healthy"
        assert parsed.baseline_model_loaded is True
        assert parsed.selected_model_key in parsed.research_models_loaded
        assert parsed.research_models_loaded[parsed.selected_model_key] is True
        assert parsed.shap_ready is True
        assert parsed.analytics_data_available is True
        assert parsed.model_version


def test_unified_health_degrades_gracefully_when_artifacts_missing(tmp_path: Path):
    empty_dir = tmp_path / "empty"
    empty_dir.mkdir()
    missing_registry = ModelRegistry(
        baseline_model_path=empty_dir / "missing.pkl",
        ml_models_dir=empty_dir,
        ml_artifacts_dir=empty_dir,
    )
    missing_analytics = PublicHealthAnalyticsService(processed_dir=empty_dir)

    backend_app.dependency_overrides[get_model_registry] = lambda: missing_registry
    backend_app.dependency_overrides[get_analytics_service] = lambda: missing_analytics
    try:
        client = TestClient(backend_app)
        res = client.get("/api/v1/health")
        assert res.status_code == 200
        parsed = V1HealthResponse.model_validate(res.json())
        assert parsed.status == "Degraded"
        assert parsed.baseline_model_loaded is False
        assert not any(parsed.research_models_loaded.values())
        assert parsed.shap_ready is False
        assert parsed.analytics_data_available is False
    finally:
        backend_app.dependency_overrides.clear()
