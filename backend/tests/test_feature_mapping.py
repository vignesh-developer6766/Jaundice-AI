"""Automated Phase 11 10-feature ILPD column mapping & pipeline parity tests."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.main import app as root_app
from backend.app.schemas.patient_schema import ILPD_COLUMN_ORDER, PatientInput
from backend.app.services.model_loader import get_model_registry

DISTINCT_SENTINEL_INPUT = {
    "age": 45,
    "gender": "  male ",
    "total_bilirubin": 1.2,
    "direct_bilirubin": 0.3,
    "alkaline_phosphotase": 180.0,
    "sgpt": 35.0,
    "sgot": 40.0,
    "total_proteins": 6.8,
    "albumin": 3.5,
    "ag_ratio": 1.0,
}


def test_patient_input_maps_all_10_ilpd_columns_without_shift():
    patient = PatientInput(**DISTINCT_SENTINEL_INPUT)
    df = patient.to_ilpd_dataframe()

    assert list(df.columns) == ILPD_COLUMN_ORDER
    row = df.iloc[0]
    assert int(row["Age"]) == 45
    assert row["Gender"] == "Male"
    assert float(row["TB"]) == 1.2
    assert float(row["DB"]) == 0.3
    assert float(row["Alkphos"]) == 180.0
    assert float(row["Sgpt"]) == 35.0
    assert float(row["Sgot"]) == 40.0
    assert float(row["TP"]) == 6.8
    assert float(row["ALB"]) == 3.5
    assert float(row["A/G Ratio"]) == 1.0


def test_v1_predict_matches_direct_hybrid_ensemble_pipeline():
    client = TestClient(root_app)
    res = client.post("/api/v1/predict", json=DISTINCT_SENTINEL_INPUT)
    assert res.status_code == 200
    body = res.json()

    # Exact echoed ILPD values match submitted distinct sentinels (no TP/ALB/SGOT shift)
    submitted = body["submitted_inputs"]
    assert submitted == {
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

    registry = get_model_registry()
    pipe = registry.get_model("hybrid_ensemble")
    assert pipe is not None

    df = PatientInput(**DISTINCT_SENTINEL_INPUT).to_ilpd_dataframe()
    direct_bin = int(pipe.predict(df)[0])
    expected_selector = 1 if direct_bin == 1 else 2
    class_1_idx = list(pipe.classes_).index(1)
    expected_prob = round(float(pipe.predict_proba(df)[0, class_1_idx]), 4)

    assert body["predicted_class"] == expected_selector
    assert body["class_1_probability"] == expected_prob
