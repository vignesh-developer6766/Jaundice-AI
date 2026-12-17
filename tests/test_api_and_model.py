"""Automated API, security, and ML pipeline verification tests for Jaundice AI.

Run in a compatible Linux environment:
    pytest -v tests/test_api_and_model.py
"""

from pathlib import Path

import joblib
import pandas as pd
import pytest
from fastapi.testclient import TestClient

import app.main as main_module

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


def test_home_route():
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data["project"] == "Jaundice AI"
    assert data["version"] == "1.0.0"


def test_health_route_when_model_loaded():
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["application"] == "Jaundice AI"
    assert data["model_loaded"] is True
    assert data["status"] == "Healthy"


def test_health_route_when_model_missing(monkeypatch):
    monkeypatch.setattr(main_module, "model", None)
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["model_loaded"] is False
    assert data["status"] == "Degraded"


def test_predict_valid_synthetic_input_prediction_only():
    response = client.post("/predict", json=VALID_SYNTHETIC_PAYLOAD)
    assert response.status_code == 200
    data = response.json()
    assert set(data.keys()) == {"project", "prediction", "result", "message"}
    assert data["prediction"] in (1, 2)
    if data["prediction"] == 1:
        assert data["result"] == "Liver Disease Class (Selector 1)"
    else:
        assert data["result"] == "Non-Liver-Disease Class (Selector 2)"
    assert "not a medical diagnosis" in data["message"].lower()


@pytest.mark.parametrize("raw_gender", ["male", "  female ", "MALE"])
def test_predict_normalizes_valid_gender(raw_gender):
    payload = {**VALID_SYNTHETIC_PAYLOAD, "gender": raw_gender}
    response = client.post("/predict", json=payload)
    assert response.status_code == 200
    assert response.json()["prediction"] in (1, 2)


@pytest.mark.parametrize("bad_gender", ["Other", "", "Unknown", "M"])
def test_predict_rejects_invalid_gender(bad_gender):
    payload = {**VALID_SYNTHETIC_PAYLOAD, "gender": bad_gender}
    response = client.post("/predict", json=payload)
    assert response.status_code == 400
    assert response.json()["detail"] == "Gender must be Male or Female."


def test_predict_missing_field_returns_422():
    payload = dict(VALID_SYNTHETIC_PAYLOAD)
    del payload["alkaline_phosphotase"]
    response = client.post("/predict", json=payload)
    assert response.status_code == 422


@pytest.mark.parametrize(
    "overrides",
    [
        {"age": 0},
        {"age": 121},
        {"age": 45.5},
        {"age": "forty"},
        {"total_bilirubin": -0.1},
        {"direct_bilirubin": -1},
        {"alkaline_phosphotase": "invalid"},
        {"sgpt": -5},
        {"sgot": -2},
        {"total_proteins": -0.5},
        {"albumin": -0.1},
        {"ag_ratio": -0.01},
    ],
)
def test_predict_invalid_values_return_422(overrides):
    payload = {**VALID_SYNTHETIC_PAYLOAD, **overrides}
    response = client.post("/predict", json=payload)
    assert response.status_code == 422


def test_predict_model_unavailable_returns_503(monkeypatch):
    monkeypatch.setattr(main_module, "model", None)
    response = client.post("/predict", json=VALID_SYNTHETIC_PAYLOAD)
    assert response.status_code == 503
    assert response.json()["detail"] == "ML model is not available."


def test_predict_internal_error_does_not_leak_details(monkeypatch):
    class BrokenModel:
        def predict(self, _df):
            raise RuntimeError("Sensitive internal path /srv/secret/model.pkl")

    monkeypatch.setattr(main_module, "model", BrokenModel())
    response = client.post("/predict", json=VALID_SYNTHETIC_PAYLOAD)
    assert response.status_code == 500
    detail = response.json()["detail"]
    assert "/srv/secret" not in detail
    assert "RuntimeError" not in detail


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


def test_saved_pipeline_matches_api_prediction():
    model_path = (
        Path(__file__).resolve().parent.parent / "models" / "liver_disease_pipeline.pkl"
    )
    pipeline = joblib.load(model_path)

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
    assert list(pipeline.feature_names_in_) == expected_columns

    for payload in (VALID_SYNTHETIC_PAYLOAD, LOWER_VALUES_SYNTHETIC_PAYLOAD):
        df = pd.DataFrame(
            [
                {
                    "Age": payload["age"],
                    "Gender": payload["gender"],
                    "TB": payload["total_bilirubin"],
                    "DB": payload["direct_bilirubin"],
                    "Alkphos": payload["alkaline_phosphotase"],
                    "Sgpt": payload["sgpt"],
                    "Sgot": payload["sgot"],
                    "TP": payload["total_proteins"],
                    "ALB": payload["albumin"],
                    "A/G Ratio": payload["ag_ratio"],
                }
            ]
        )
        direct_pred = int(pipeline.predict(df)[0])
        api_pred = client.post("/predict", json=payload).json()["prediction"]
        assert api_pred == direct_pred
        assert direct_pred in (1, 2)


def test_predict_preserves_exact_10_feature_column_mapping(monkeypatch):
    captured = {}

    class SpyModel:
        def predict(self, df):
            captured["columns"] = list(df.columns)
            captured["row"] = df.iloc[0].to_dict()
            return [2]

    monkeypatch.setattr(main_module, "model", SpyModel())

    payload = {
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
    response = client.post("/predict", json=payload)
    assert response.status_code == 200
    assert captured["columns"] == [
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
    assert captured["row"] == {
        "Age": 45,
        "Gender": "Male",
        "TB": 1.2,
        "DB": 0.3,
        "Alkphos": 180.0,
        "Sgpt": 35.0,
        "Sgot": 40.0,
        "TP": 6.8,
        "ALB": 3.5,
        "A/G Ratio": 1.0,
    }
