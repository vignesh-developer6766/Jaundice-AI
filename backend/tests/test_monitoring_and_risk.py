"""Automated Phase 3 tests for /api/v1/models/status monitoring and experimental risk bands."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from app.main import app as root_app
from backend.app.database.session import get_db, get_session_factory, init_db, seed_model_versions
from backend.app.schemas.prediction_schema import ModelStatusResponse, V1PredictionResponse
from backend.app.services.model_loader import ModelRegistry, get_model_registry
from backend.app.services.monitoring_service import monitoring_service
from backend.app.services.prediction_service import classify_experimental_band

SAMPLE_PATIENT = {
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


def test_experimental_band_thresholds_and_disclaimer():
    assert "Low" in classify_experimental_band(0.0)
    assert "Low" in classify_experimental_band(0.3999)
    assert "Moderate" in classify_experimental_band(0.40)
    assert "Moderate" in classify_experimental_band(0.6999)
    assert "High" in classify_experimental_band(0.70)
    assert "High" in classify_experimental_band(1.0)


def test_models_status_monitoring_tracks_predictions_and_db(tmp_path: Path):
    db_url = f"sqlite:///{(tmp_path / 'status_test.db').as_posix()}"
    init_db(db_url)
    factory = get_session_factory(db_url)
    with factory() as db:
        seed_model_versions(db)

    def override_get_db():
        db = factory()
        try:
            yield db
        finally:
            db.close()

    monitoring_service.reset()
    root_app.dependency_overrides[get_db] = override_get_db
    try:
        client = TestClient(root_app)

        pred = client.post("/api/v1/predict", json=SAMPLE_PATIENT)
        assert pred.status_code == 200
        pred_parsed = V1PredictionResponse.model_validate(pred.json())
        assert "Low Experimental Probability Band" in pred_parsed.experimental_risk_band
        assert "does not indicate clinical jaundice" in pred_parsed.band_methodology_note.lower()

        status_res = client.get("/api/v1/models/status")
        assert status_res.status_code == 200
        status_parsed = ModelStatusResponse.model_validate(status_res.json())
        assert status_parsed.status == "Operational"
        assert status_parsed.database_connected is True
        assert status_parsed.registered_model_rows == 4
        assert status_parsed.total_predictions == 1
        assert status_parsed.predictions_by_model["hybrid_ensemble"] == 1
        assert status_parsed.avg_response_time_ms >= 0.0
        assert "not clinically active" in status_parsed.drift_monitoring_status.lower()

        # Verify error counter increments cleanly when model registry unavailable
        empty_dir = tmp_path / "empty_reg"
        empty_dir.mkdir()
        root_app.dependency_overrides[get_model_registry] = lambda: ModelRegistry(
            baseline_model_path=empty_dir / "none.pkl",
            ml_models_dir=empty_dir,
            ml_artifacts_dir=empty_dir,
        )
        err_res = client.post("/api/v1/predict", json=SAMPLE_PATIENT)
        assert err_res.status_code == 503

        after_err = client.get("/api/v1/models/status")
        assert after_err.status_code == 200
        assert after_err.json()["total_errors"] == 1
    finally:
        root_app.dependency_overrides.clear()
