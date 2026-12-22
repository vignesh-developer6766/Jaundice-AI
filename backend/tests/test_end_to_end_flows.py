"""Cross-module backend integration tests spanning Modules 1 through 9 and Admin RBAC."""

from __future__ import annotations

import io
from pathlib import Path

from fastapi.testclient import TestClient
from PIL import Image

from backend.app.core.security import hash_password
from backend.app.database.session import get_db, get_session_factory, init_db, seed_model_versions
from backend.app.main import create_app
from backend.app.models.entities import User

SAMPLE_INPUT = {
    "age": 48,
    "gender": "Female",
    "total_bilirubin": 2.4,
    "direct_bilirubin": 1.1,
    "alkaline_phosphotase": 240.0,
    "sgpt": 68.0,
    "sgot": 74.0,
    "total_proteins": 6.4,
    "albumin": 3.2,
    "ag_ratio": 1.0,
}


def _make_e2e_client(tmp_path: Path) -> TestClient:
    db_url = f"sqlite:///{(tmp_path / 'e2e_suite.db').as_posix()}"
    init_db(db_url)
    factory = get_session_factory(db_url)
    with factory() as db:
        seed_model_versions(db)
        db.add(
            User(
                email="e2e-admin@example.org",
                full_name="E2E Admin",
                hashed_password=hash_password("AdminE2EPass!99"),
                role="admin",
            )
        )
        db.commit()

    app = create_app()

    def override_get_db():
        db = factory()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    return TestClient(app)


def test_full_research_workflow_end_to_end(tmp_path: Path):
    """Exercise health, auth, patient history, ML+SHAP, PDF, CV, WHO analytics, assistant, and admin."""
    client = _make_e2e_client(tmp_path)

    # 1. Unified Health & Model Status
    health = client.get("/api/v1/health")
    assert health.status_code == 200
    assert health.json()["status"] == "Healthy"

    # 2. Register researcher & sign in
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": "e2e-clinician@example.org",
            "full_name": "E2E Researcher",
            "password": "StrongE2EPassword!1",
        },
    )
    assert reg.status_code == 201
    user_headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    # 3. Create coded patient profile & record ML+SHAP assessment
    pat = client.post(
        "/api/v1/patients",
        headers=user_headers,
        json={"patient_code": "SUBJ-E2E-001", "display_label": "E2E Cohort Case", "notes": "Synthetic E2E"},
    )
    assert pat.status_code == 201
    patient_id = pat.json()["id"]

    rec = client.post(
        f"/api/v1/patients/{patient_id}/assessments",
        headers=user_headers,
        json={**SAMPLE_INPUT, "model_key": "hybrid_ensemble"},
    )
    assert rec.status_code == 201
    rec_body = rec.json()
    assert rec_body["sgot"] == 74.0
    assert rec_body["total_proteins"] == 6.4
    assert rec_body["albumin"] == 3.2
    assert rec_body["ag_ratio"] == 1.0
    assert len(rec_body["predictions"]) == 1
    assert rec_body["predictions"][0]["predicted_class"] in (1, 2)

    explain_res = client.post("/api/v1/explain", json=SAMPLE_INPUT)
    assert explain_res.status_code == 200
    assert len(explain_res.json()["feature_contributions"]) == 10

    # 4. Longitudinal history + CSV export + PDF generation linked to assessment_id
    hist = client.get(f"/api/v1/patients/{patient_id}/history", headers=user_headers)
    assert hist.status_code == 200
    assert len(hist.json()["assessments"]) == 1

    csv_res = client.get(f"/api/v1/patients/{patient_id}/export.csv", headers=user_headers)
    assert csv_res.status_code == 200
    assert "SUBJ-E2E-001" in csv_res.text

    pdf_res = client.post(
        "/api/v1/reports/generate",
        headers=user_headers,
        json={
            "patient_inputs": SAMPLE_INPUT,
            "model_key": "hybrid_ensemble",
            "include_shap": True,
            "assessment_id": rec_body["id"],
        },
    )
    assert pdf_res.status_code == 200
    assert pdf_res.headers["content-type"].startswith("application/pdf")
    assert pdf_res.content[:4] == b"%PDF"

    # 5. Global WHO Analytics & Experimental Eye Analysis Status
    who_res = client.get("/api/v1/analytics/overview")
    assert who_res.status_code == 200
    assert "Global Health Observatory (GHO)" in who_res.json()["source"]

    img = Image.new("RGB", (240, 180), color=(235, 232, 224))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    eye_res = client.post(
        "/api/v1/eye-analysis",
        files={"file": ("e2e_eye.png", buf.getvalue(), "image/png")},
    )
    assert eye_res.status_code == 200
    assert eye_res.json()["trained_model_available"] is False

    # 6. AI Health Assistant educational query & safety refusal
    chat_res = client.post(
        "/api/v1/assistant/chat",
        json={"message": "Explain Total Bilirubin and SHAP contributions."},
    )
    assert chat_res.status_code == 200
    assert chat_res.json()["safety_refusal"] is False

    refuse_res = client.post(
        "/api/v1/assistant/chat",
        json={"message": "Prescribe dosage for my liver patient."},
    )
    assert refuse_res.status_code == 200
    assert refuse_res.json()["safety_refusal"] is True

    # 7. Telemetry + Admin RBAC Overview
    login_admin = client.post(
        "/api/v1/auth/login",
        json={"email": "e2e-admin@example.org", "password": "AdminE2EPass!99"},
    )
    assert login_admin.status_code == 200
    admin_headers = {"Authorization": f"Bearer {login_admin.json()['access_token']}"}

    admin_res = client.get("/api/v1/admin/overview", headers=admin_headers)
    assert admin_res.status_code == 200
    counts = admin_res.json()["table_counts"]
    assert counts["patients"] >= 1
    assert counts["assessments"] >= 1
    assert counts["generated_reports"] >= 1
