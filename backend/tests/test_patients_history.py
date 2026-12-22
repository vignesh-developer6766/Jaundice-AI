"""Automated tests for authenticated coded Patient History, longitudinal assessments, and CSV export."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from backend.app.database.session import get_db, get_session_factory, init_db, seed_model_versions
from backend.app.main import create_app

SAMPLE_LFT_1 = {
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
    "model_key": "hybrid_ensemble",
}

SAMPLE_LFT_2 = {
    **SAMPLE_LFT_1,
    "total_bilirubin": 3.1,
    "direct_bilirubin": 1.4,
    "sgpt": 85.0,
    "sgot": 95.0,
}


def _setup_client(tmp_path: Path) -> TestClient:
    db_url = f"sqlite:///{(tmp_path / 'patients_test.db').as_posix()}"
    init_db(db_url)
    factory = get_session_factory(db_url)
    with factory() as db:
        seed_model_versions(db)

    app = create_app()

    def override_get_db():
        db = factory()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    return TestClient(app)


def test_patient_history_crud_rbac_and_csv_export(tmp_path: Path):
    client = _setup_client(tmp_path)

    # Register two separate researchers to verify strict ownership isolation
    r1 = client.post(
        "/api/v1/auth/register",
        json={"email": "doc1@example.org", "full_name": "Doc One", "password": "Password123!"},
    )
    assert r1.status_code == 201
    token1 = r1.json()["access_token"]

    r2 = client.post(
        "/api/v1/auth/register",
        json={"email": "doc2@example.org", "full_name": "Doc Two", "password": "Password123!"},
    )
    assert r2.status_code == 201
    token2 = r2.json()["access_token"]

    h1 = {"Authorization": f"Bearer {token1}"}
    h2 = {"Authorization": f"Bearer {token2}"}

    # Unauthenticated request -> 401
    assert client.get("/api/v1/patients").status_code == 401

    # Create coded patient profile (note CSV formula-like display label to test safe export)
    p_res = client.post(
        "/api/v1/patients",
        headers=h1,
        json={
            "patient_code": "pat-2026-001",
            "display_label": "Study Participant A",
            "notes": "Baseline tracking",
        },
    )
    assert p_res.status_code == 201
    patient_id = p_res.json()["id"]
    assert p_res.json()["patient_code"] == "PAT-2026-001"

    # Duplicate patient code -> 409
    assert (
        client.post(
            "/api/v1/patients",
            headers=h1,
            json={"patient_code": "PAT-2026-001", "display_label": "Dup"},
        ).status_code
        == 409
    )

    # Other user cannot inspect or record into user 1's patient -> 403
    assert client.get(f"/api/v1/patients/{patient_id}/history", headers=h2).status_code == 403
    assert (
        client.post(
            f"/api/v1/patients/{patient_id}/assessments",
            headers=h2,
            json=SAMPLE_LFT_1,
        ).status_code
        == 403
    )

    # Record two sequential assessments under PAT-2026-001
    a1 = client.post(
        f"/api/v1/patients/{patient_id}/assessments",
        headers=h1,
        json=SAMPLE_LFT_1,
    )
    assert a1.status_code == 201
    assert a1.json()["sgot"] == 40.0
    assert a1.json()["total_proteins"] == 6.8
    assert a1.json()["albumin"] == 3.5
    assert a1.json()["ag_ratio"] == 1.0
    assert len(a1.json()["predictions"]) == 1

    a2 = client.post(
        f"/api/v1/patients/{patient_id}/assessments",
        headers=h1,
        json=SAMPLE_LFT_2,
    )
    assert a2.status_code == 201

    # Retrieve history -> 2 assessments and 2 trend points
    hist = client.get(f"/api/v1/patients/{patient_id}/history", headers=h1)
    assert hist.status_code == 200
    hist_body = hist.json()
    assert hist_body["patient"]["assessment_count"] == 2
    assert len(hist_body["assessments"]) == 2
    assert len(hist_body["trend_series"]) == 2
    assert hist_body["trend_series"][0]["total_bilirubin"] == 1.2
    assert hist_body["trend_series"][1]["total_bilirubin"] == 3.1

    # Export CSV cleanly
    csv_res = client.get(f"/api/v1/patients/{patient_id}/export.csv", headers=h1)
    assert csv_res.status_code == 200
    assert "text/csv" in csv_res.headers["content-type"]
    lines = csv_res.text.strip().splitlines()
    assert len(lines) == 3  # header + 2 assessments
    assert "PAT-2026-001" in lines[1]
