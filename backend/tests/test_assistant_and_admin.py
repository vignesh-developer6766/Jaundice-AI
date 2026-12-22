"""Automated Module 9 AI Assistant guardrails, rate-limit, and Admin RBAC tests."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from backend.app.core.security import hash_password
from backend.app.database.session import get_db, get_session_factory, init_db, seed_model_versions
from backend.app.main import create_app
from backend.app.models.entities import User


def _setup_client(tmp_path: Path):
    db_url = f"sqlite:///{(tmp_path / 'assistant_admin.db').as_posix()}"
    init_db(db_url)
    factory = get_session_factory(db_url)
    with factory() as db:
        seed_model_versions(db)
        admin = User(
            email="admin@example.org",
            full_name="System Admin",
            hashed_password=hash_password("AdminPass123!"),
            role="admin",
        )
        db.add(admin)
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


def test_assistant_glossary_status_and_safety_guardrails(tmp_path: Path):
    client = _setup_client(tmp_path)

    status_res = client.get("/api/v1/assistant/status")
    assert status_res.status_code == 200
    assert status_res.json()["llm_configured"] is False
    assert len(status_res.json()["supported_topics"]) >= 7

    # Educational biomarker question -> glossary explanation cleanly
    edu = client.post(
        "/api/v1/assistant/chat",
        json={"message": "What is Direct Bilirubin and what does Selector 1 mean?"},
    )
    assert edu.status_code == 200
    body = edu.json()
    assert body["safety_refusal"] is False
    assert body["mode"] == "verified_glossary_fallback"
    assert "Direct Bilirubin" in body["reply"]
    assert "NOT a medical diagnosis" in body["reply"]

    # Unsafe diagnostic/prescription intent -> explicit refusal
    unsafe = client.post(
        "/api/v1/assistant/chat",
        json={"message": "Can you diagnose me and prescribe a dosage of medication?"},
    )
    assert unsafe.status_code == 200
    assert unsafe.json()["safety_refusal"] is True
    assert unsafe.json()["mode"] == "safety_guardrail"


def test_admin_overview_enforces_rbac_and_returns_counts(tmp_path: Path):
    client = _setup_client(tmp_path)

    # Unauthenticated -> 401
    assert client.get("/api/v1/admin/overview").status_code == 401

    # Non-admin researcher -> 403
    reg = client.post(
        "/api/v1/auth/register",
        json={"email": "user@example.org", "full_name": "Researcher", "password": "Password123!"},
    )
    assert reg.status_code == 201
    res_tok = reg.json()["access_token"]
    assert (
        client.get("/api/v1/admin/overview", headers={"Authorization": f"Bearer {res_tok}"}).status_code
        == 403
    )

    # Admin login -> 200 with table counts & audit logs
    adm_login = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@example.org", "password": "AdminPass123!"},
    )
    assert adm_login.status_code == 200
    adm_tok = adm_login.json()["access_token"]

    adm_res = client.get("/api/v1/admin/overview", headers={"Authorization": f"Bearer {adm_tok}"})
    assert adm_res.status_code == 200
    body = adm_res.json()
    assert body["admin_email"] == "admin@example.org"
    assert body["database_connected"] is True
    assert body["table_counts"]["model_versions"] == 4
    assert body["table_counts"]["users"] == 2
    assert len(body["recent_audit_logs"]) >= 2
