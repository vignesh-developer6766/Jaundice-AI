"""Automated Module 8 PDF generation, layout, missing fields, long text & security tests."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from backend.app.database.session import get_db, get_session_factory, init_db, seed_model_versions
from backend.app.main import create_app

VALID_INPUTS = {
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


def _setup_client(tmp_path: Path) -> TestClient:
    db_url = f"sqlite:///{(tmp_path / 'reports_test.db').as_posix()}"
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


def test_pdf_generation_with_shap_chart_and_download_headers(tmp_path: Path):
    client = _setup_client(tmp_path)
    res = client.post(
        "/api/v1/reports/generate",
        json={
            "patient_inputs": VALID_INPUTS,
            "model_key": "hybrid_ensemble",
            "include_shap": True,
            "patient_code": "PAT-PDF-01",
            "eye_analysis_summary": "Not included (experimental CV awaiting clinical dataset).",
            "notes": "Synthetic validation sample.",
        },
    )
    assert res.status_code == 200
    assert res.headers["content-type"] == "application/pdf"
    assert 'attachment; filename="jaundice_ai_report_' in res.headers["content-disposition"]
    assert len(res.headers.get("x-report-id", "")) >= 32
    assert res.content.startswith(b"%PDF-1.")
    assert b"%%EOF" in res.content[-128:]
    # Includes embedded SHAP PNG stream -> multi-KB valid PDF
    assert len(res.content) > 15_000


def test_pdf_handles_missing_optional_fields_long_text_and_xml_escaping(tmp_path: Path):
    client = _setup_client(tmp_path)

    # 1. Missing optional fields & SHAP omitted
    res_min = client.post(
        "/api/v1/reports/generate",
        json={"patient_inputs": VALID_INPUTS, "include_shap": False},
    )
    assert res_min.status_code == 200
    assert res_min.content.startswith(b"%PDF-1.")

    # 2. Long wrapping notes (> 2500 chars) + dangerous unclosed XML/HTML tags (ReportLab XSS hardening)
    long_malicious_notes = (
        "<script>alert('xss')</script> & <b>unclosed bold <para>tag</b> "
        + ("Synthetic longitudinal clinical research paragraph. " * 60)
    )
    res_long = client.post(
        "/api/v1/reports/generate",
        json={
            "patient_inputs": VALID_INPUTS,
            "include_shap": False,
            "patient_code": "<TEST & CODE>",
            "notes": long_malicious_notes,
        },
    )
    assert res_long.status_code == 200
    assert res_long.content.startswith(b"%PDF-1.")


def test_pdf_validation_and_authenticated_assessment_rbac(tmp_path: Path):
    client = _setup_client(tmp_path)

    # Invalid negative lab value -> 422
    assert (
        client.post(
            "/api/v1/reports/generate",
            json={"patient_inputs": {**VALID_INPUTS, "total_bilirubin": -1.0}},
        ).status_code
        == 422
    )

    # Authenticated assessment export + DB GeneratedReport row + RBAC 403 isolation
    u1 = client.post(
        "/api/v1/auth/register",
        json={"email": "rep1@example.org", "full_name": "Rep One", "password": "Password123!"},
    ).json()["access_token"]
    u2 = client.post(
        "/api/v1/auth/register",
        json={"email": "rep2@example.org", "full_name": "Rep Two", "password": "Password123!"},
    ).json()["access_token"]

    pat = client.post(
        "/api/v1/patients",
        headers={"Authorization": f"Bearer {u1}"},
        json={"patient_code": "PAT-REP-99", "display_label": "Report Case"},
    ).json()
    assess = client.post(
        f"/api/v1/patients/{pat['id']}/assessments",
        headers={"Authorization": f"Bearer {u1}"},
        json={**VALID_INPUTS, "model_key": "hybrid_ensemble"},
    ).json()

    # Unauthenticated export by assessment_id -> 401
    assert (
        client.post("/api/v1/reports/generate", json={"assessment_id": assess["id"]}).status_code
        == 401
    )
    # Wrong user -> 403
    assert (
        client.post(
            "/api/v1/reports/generate",
            headers={"Authorization": f"Bearer {u2}"},
            json={"assessment_id": assess["id"]},
        ).status_code
        == 403
    )
    # Owner -> 200 PDF
    ok = client.post(
        "/api/v1/reports/generate",
        headers={"Authorization": f"Bearer {u1}"},
        json={"assessment_id": assess["id"]},
    )
    assert ok.status_code == 200
    assert ok.content.startswith(b"%PDF-1.")
