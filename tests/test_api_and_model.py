"""Root API validation, selected-model inference, and compatibility tests."""

import pandas as pd
import pytest
from fastapi.testclient import TestClient

import app.main as main_module
from backend.app.schemas.patient_schema import ModelKey
from backend.app.services.model_loader import ModelRegistry, get_model_registry

client = TestClient(main_module.app)

VALID_SYNTHETIC_PAYLOAD = {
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

LOWER_VALUES_SYNTHETIC_PAYLOAD = {
    "age": 29,
    "gender": "Female",
    "total_bilirubin": 0.7,
    "direct_bilirubin": 0.1,
    "alkaline_phosphotase": 160.0,
    "sgpt": 18.0,
    "sgot": 20.0,
    "total_proteins": 7.1,
    "albumin": 4.0,
    "ag_ratio": 1.2,
}


def test_root_health_and_model_info_report_selected_artifacts():
    health = client.get("/health")
    assert health.status_code == 200
    assert health.json()["model_loaded"] is True
    assert health.json()["model_key"] in (
        "hybrid_ensemble",
        "logistic_regression",
        "random_forest",
        "xgboost",
        "stacking",
    )

    model_info = client.get("/model-info")
    assert model_info.status_code == 200
    info = model_info.json()
    assert info["loaded"] is True
    assert info["model_key"] == health.json()["model_key"]
    assert 0 <= info["thresholds"]["decision"] <= 1


def test_model_registry_uses_selected_model_metadata_and_thresholds(tmp_path):
    artifact_dir = tmp_path / "artifacts"
    metadata_dir = artifact_dir / "metadata"
    models_dir = tmp_path / "models"
    metadata_dir.mkdir(parents=True)
    models_dir.mkdir()
    (metadata_dir / "selected_model.json").write_text(
        (
            '{"model_key":"stacking","selection_metric":"repeated_cv_roc_auc",'
            '"thresholds":{"decision":0.62,"probability_bands":'
            '{"low_moderate":0.31,"moderate_high":0.76}}}'
        ),
        encoding="utf-8",
    )
    registry = ModelRegistry(
        baseline_model_path=tmp_path / "missing.pkl",
        ml_models_dir=models_dir,
        ml_artifacts_dir=artifact_dir,
    )
    assert registry.selected_model_key == "stacking"
    assert registry.get_thresholds() == {
        "decision": 0.62,
        "low_moderate": 0.31,
        "moderate_high": 0.76,
    }


def test_model_key_schema_includes_stacking():
    assert ModelKey.__args__ == (
        "hybrid_ensemble",
        "logistic_regression",
        "random_forest",
        "xgboost",
        "stacking",
    )


def test_root_predict_returns_screening_probability_and_disclaimer():
    response = client.post("/predict", json=VALID_SYNTHETIC_PAYLOAD)
    assert response.status_code == 200
    data = response.json()
    assert data["prediction"] in (1, 2)
    assert data["predicted_class"] == data["prediction"]
    assert 0 <= data["class_1_probability"] <= 1
    assert data["model_key"]
    assert "not a medical diagnosis" in data["disclaimer"].lower()
    assert "not a medical diagnosis" in data["message"].lower()
    assert data["experimental_risk_band"]


@pytest.mark.parametrize("raw_gender", ["male", "  female ", "MALE"])
def test_predict_normalizes_valid_gender(raw_gender):
    payload = {**VALID_SYNTHETIC_PAYLOAD, "gender": raw_gender}
    response = client.post("/predict", json=payload)
    assert response.status_code == 200
    assert response.json()["prediction"] in (1, 2)


@pytest.mark.parametrize(
    "overrides",
    [
        {"gender": "Other"},
        {"gender": ""},
        {"age": 0},
        {"age": 121},
        {"age": 45.5},
        {"total_bilirubin": -0.1},
        {"total_bilirubin": 101},
        {"direct_bilirubin": -1},
        {"direct_bilirubin": 3.5},
        {"alkaline_phosphotase": 10001},
        {"sgpt": -5},
        {"sgot": 10001},
        {"total_proteins": 20.1},
        {"albumin": -0.1},
        {"ag_ratio": 10.1},
    ],
)
def test_predict_rejects_invalid_and_impossible_values(overrides):
    payload = {**VALID_SYNTHETIC_PAYLOAD, **overrides}
    response = client.post("/predict", json=payload)
    assert response.status_code == 422


def test_predict_missing_field_returns_422():
    payload = dict(VALID_SYNTHETIC_PAYLOAD)
    del payload["alkaline_phosphotase"]
    response = client.post("/predict", json=payload)
    assert response.status_code == 422


def test_predict_model_unavailable_returns_503(tmp_path):
    empty_dir = tmp_path / "missing_model_artifacts"
    empty_dir.mkdir()
    unavailable_registry = ModelRegistry(
        baseline_model_path=empty_dir / "none.pkl",
        ml_models_dir=empty_dir,
        ml_artifacts_dir=empty_dir,
    )
    main_module.app.dependency_overrides[get_model_registry] = lambda: unavailable_registry
    try:
        response = client.post("/predict", json=VALID_SYNTHETIC_PAYLOAD)
        assert response.status_code == 503
        assert "missing_model_artifacts" not in response.json()["detail"]
    finally:
        main_module.app.dependency_overrides.clear()


def test_predict_internal_error_does_not_leak_details(monkeypatch):
    registry = get_model_registry()

    class BrokenModel:
        classes_ = [0, 1]

        def predict_proba(self, _df):
            raise RuntimeError("Sensitive internal path /srv/secret/model.pkl")

    monkeypatch.setattr(registry, "get_model", lambda _model_key=None: BrokenModel())
    main_module.app.dependency_overrides[get_model_registry] = lambda: registry
    try:
        response = client.post("/predict", json=VALID_SYNTHETIC_PAYLOAD)
        assert response.status_code == 500
        detail = response.json()["detail"]
        assert "/srv/secret" not in detail
        assert "RuntimeError" not in detail
    finally:
        main_module.app.dependency_overrides.clear()


def test_cors_allows_configured_origin_and_blocks_unknown():
    allowed = client.options(
        "/predict",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "POST",
        },
    )
    assert allowed.headers.get("access-control-allow-origin") == "http://localhost:5173"

    blocked = client.options(
        "/predict",
        headers={
            "Origin": "https://untrusted.example.com",
            "Access-Control-Request-Method": "POST",
        },
    )
    assert "access-control-allow-origin" not in blocked.headers


def test_unversioned_country_and_mortality_routes_expose_source_data():
    countries = client.get(
        "/countries",
        params={"year": 2019, "age_group": "All ages", "sex": "Female"},
    )
    assert countries.status_code == 200
    assert countries.json()["records"]
    assert all(record["sex"] == "Female" for record in countries.json()["records"])

    mortality = client.get(
        "/mortality",
        params={"country": "IND", "year": 2019, "age_group": "All ages", "sex": "Female"},
    )
    assert mortality.status_code == 200
    body = mortality.json()
    assert body["source"]
    assert body["records"]
    assert all(record["country_code"] == "IND" for record in body["records"])

    invalid_country_year = client.get("/countries", params={"year": 2020})
    assert invalid_country_year.status_code == 422


def test_selected_pipeline_probability_matches_api():
    registry = get_model_registry()
    pipeline = registry.get_model()
    assert pipeline is not None
    expected_columns = [
        "Age",
        "Gender",
        "TB",
        "DB",
        "Alkphos",
        "Sgpt",
        "Sgot",
        "TP",
        "ALB",
        "A/G Ratio",
    ]

    for payload in (VALID_SYNTHETIC_PAYLOAD, LOWER_VALUES_SYNTHETIC_PAYLOAD):
        df = pd.DataFrame(
            [
                {
                    "Age": payload["age"],
                    "Gender": payload["gender"].strip().title(),
                    "TB": payload["total_bilirubin"],
                    "DB": payload["direct_bilirubin"],
                    "Alkphos": payload["alkaline_phosphotase"],
                    "Sgpt": payload["sgpt"],
                    "Sgot": payload["sgot"],
                    "TP": payload["total_proteins"],
                    "ALB": payload["albumin"],
                    "A/G Ratio": payload["ag_ratio"],
                }
            ],
            columns=expected_columns,
        )
        class_1_idx = list(pipeline.classes_).index(1)
        expected_probability = float(pipeline.predict_proba(df)[0, class_1_idx])
        expected_class = 1 if expected_probability >= registry.get_thresholds()["decision"] else 2
        response = client.post("/predict", json=payload)
        assert response.status_code == 200
        assert response.json()["predicted_class"] == expected_class
        assert response.json()["class_1_probability"] == round(expected_probability, 4)
