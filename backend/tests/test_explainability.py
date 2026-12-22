"""Automated Phase 11 tests for /api/v1/explain and /api/v1/explain/global."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from app.main import app as root_app
from backend.app.schemas.patient_schema import ILPD_COLUMN_ORDER
from backend.app.schemas.prediction_schema import V1ExplainResponse, V1GlobalExplainResponse
from backend.app.services.model_loader import ModelRegistry, get_model_registry

SYNTHETIC_PATIENT = {
    "age": 52,
    "gender": "Male",
    "total_bilirubin": 3.4,
    "direct_bilirubin": 1.6,
    "alkaline_phosphotase": 280.0,
    "sgpt": 78.0,
    "sgot": 92.0,
    "total_proteins": 6.2,
    "albumin": 2.9,
    "ag_ratio": 0.88,
}


def test_v1_explain_patient_shap_additivity_and_consistency():
    client = TestClient(root_app)

    pred_res = client.post("/api/v1/predict", json=SYNTHETIC_PATIENT)
    assert pred_res.status_code == 200
    pred_body = pred_res.json()

    exp_res = client.post("/api/v1/explain", json=SYNTHETIC_PATIENT)
    assert exp_res.status_code == 200
    parsed = V1ExplainResponse.model_validate(exp_res.json())

    assert parsed.feature_names == ILPD_COLUMN_ORDER
    assert set(parsed.shap_values.keys()) == set(ILPD_COLUMN_ORDER)
    assert len(parsed.feature_contributions) == 10
    assert [c.rank for c in parsed.feature_contributions] == list(range(1, 11))
    assert parsed.predicted_class == pred_body["predicted_class"]
    assert abs(parsed.class_1_probability - pred_body["class_1_probability"]) < 1e-3
    assert parsed.additivity_error < 1e-9
    assert abs(parsed.reconstructed_probability - parsed.class_1_probability) < 1e-4
    assert "causation" in parsed.disclaimer.lower()


def test_v1_explain_global_summary():
    client = TestClient(root_app)
    res = client.get("/api/v1/explain/global")
    assert res.status_code == 200
    parsed = V1GlobalExplainResponse.model_validate(res.json())
    assert len(parsed.global_feature_importance) == 10
    assert parsed.evaluated_samples == 114
    assert parsed.max_additivity_error < 1e-12


def test_v1_explain_unavailable_returns_safe_503(tmp_path: Path):
    empty_dir = tmp_path / "no_shap"
    empty_dir.mkdir()
    broken_reg = ModelRegistry(
        baseline_model_path=empty_dir / "none.pkl",
        ml_models_dir=empty_dir,
        ml_artifacts_dir=empty_dir,
    )
    root_app.dependency_overrides[get_model_registry] = lambda: broken_reg
    try:
        client = TestClient(root_app)
        res_ind = client.post("/api/v1/explain", json=SYNTHETIC_PATIENT)
        assert res_ind.status_code == 503
        assert "no_shap" not in res_ind.json()["detail"]

        res_glob = client.get("/api/v1/explain/global")
        assert res_glob.status_code == 503
    finally:
        root_app.dependency_overrides.clear()
