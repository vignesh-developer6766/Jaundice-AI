"""Automated Phase 11 tests for /api/v1/predict and /api/v1/models/metrics."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient
import pytest

from app.main import app as root_app
from backend.app.schemas.prediction_schema import ModelMetricsResponse, V1PredictionResponse
from backend.app.services.model_loader import ModelRegistry, get_model_registry

VALID_PATIENT = {
    "age": 45,
    "gender": "Male",
    "total_bilirubin": 1.2,
    "direct_bilirubin": 0.3,
    "alkaline_phosphotase": 180.0,
    "sgpt": 35.0,
    "sgot": 40.0,
    "total_proteins": 6.8,
    "albumin": 3.5,
    "ag_ratio": 1.0,
}


@pytest.mark.parametrize(
    "model_key",
    ["hybrid_ensemble", "logistic_regression", "random_forest", "xgboost"],
)
def test_v1_predict_all_trained_research_models(model_key: str):
    client = TestClient(root_app)
    res = client.post("/api/v1/predict", params={"model_key": model_key}, json=VALID_PATIENT)
    assert res.status_code == 200
    parsed = V1PredictionResponse.model_validate(res.json())
    assert parsed.predicted_class in (1, 2)
    assert parsed.model_key == model_key
    assert 0.0 <= parsed.class_1_probability <= 1.0
    assert "not certainty" in parsed.probability_note.lower() or "not" in parsed.probability_note.lower()
    assert "not a medical diagnosis" in parsed.disclaimer.lower()


def test_v1_predict_validation_errors():
    client = TestClient(root_app)

    bad_gender = client.post(
        "/api/v1/predict",
        json={**VALID_PATIENT, "gender": "Unknown"},
    )
    assert bad_gender.status_code == 422

    negative_tb = client.post(
        "/api/v1/predict",
        json={**VALID_PATIENT, "total_bilirubin": -1.5},
    )
    assert negative_tb.status_code == 422

    missing_field = dict(VALID_PATIENT)
    del missing_field["ag_ratio"]
    res_missing = client.post("/api/v1/predict", json=missing_field)
    assert res_missing.status_code == 422


def test_v1_models_metrics_and_unavailable_handling(tmp_path: Path):
    client = TestClient(root_app)
    metrics_res = client.get("/api/v1/models/metrics")
    assert metrics_res.status_code == 200
    parsed = ModelMetricsResponse.model_validate(metrics_res.json())
    assert parsed.model_version == "2.0.0-hybrid-research"
    assert len(parsed.test_comparison) == 4
    assert parsed.paper_discrepancy_audit is not None
    assert parsed.paper_discrepancy_audit["discrepancy_detected"] is True

    empty_dir = tmp_path / "missing_models"
    empty_dir.mkdir()
    missing_reg = ModelRegistry(
        baseline_model_path=empty_dir / "none.pkl",
        ml_models_dir=empty_dir,
        ml_artifacts_dir=empty_dir,
    )
    root_app.dependency_overrides[get_model_registry] = lambda: missing_reg
    try:
        res_503 = client.post("/api/v1/predict", json=VALID_PATIENT)
        assert res_503.status_code == 503
        assert "missing_models" not in res_503.json()["detail"]

        metrics_503 = client.get("/api/v1/models/metrics")
        assert metrics_503.status_code == 503
    finally:
        root_app.dependency_overrides.clear()
