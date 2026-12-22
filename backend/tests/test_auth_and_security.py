"""Automated Phase 3 authentication, password hashing, JWT, RBAC, and rate-limiter tests."""

from __future__ import annotations

from datetime import timedelta
from pathlib import Path

from fastapi import Depends
from fastapi.testclient import TestClient

from backend.app.core.security import (
    SlidingWindowRateLimiter,
    create_access_token,
    hash_password,
    require_roles,
    verify_password,
)
from backend.app.database.session import get_db, get_session_factory, init_db
from backend.app.main import create_app
from backend.app.models.entities import AuditLog, User


def test_password_hashing_and_constant_time_verification():
    hashed = hash_password("ClinicalResearch#2026")
    assert hashed.startswith("pbkdf2_sha256$")
    assert verify_password("ClinicalResearch#2026", hashed) is True
    assert verify_password("WrongPassword", hashed) is False
    assert verify_password("ClinicalResearch#2026", "malformed-hash") is False


def test_auth_register_login_profile_rbac_and_audit(tmp_path: Path):
    db_url = f"sqlite:///{(tmp_path / 'auth_test.db').as_posix()}"
    init_db(db_url)
    factory = get_session_factory(db_url)

    app = create_app()

    @app.get("/api/v1/_test_admin_only")
    def admin_only_probe(_user: User = Depends(require_roles("admin"))):
        return {"ok": True}

    def override_get_db():
        db = factory()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    client = TestClient(app)

    # Admin role escalation on public register is rejected with 422
    bad_role = client.post(
        "/api/v1/auth/register",
        json={
            "email": "attacker@example.org",
            "full_name": "Bad Role",
            "password": "Password123!",
            "requested_role": "admin",
        },
    )
    assert bad_role.status_code == 422

    # Valid registration -> 201 + token
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": "Researcher@Example.org",
            "full_name": "Ada Lovelace",
            "password": "Password123!",
            "requested_role": "researcher",
        },
    )
    assert reg.status_code == 201
    reg_body = reg.json()
    assert reg_body["token_type"] == "bearer"
    assert reg_body["user"]["email"] == "researcher@example.org"
    assert reg_body["user"]["role"] == "researcher"
    assert "hashed_password" not in reg_body["user"]

    # Duplicate email -> 409
    dup = client.post(
        "/api/v1/auth/register",
        json={
            "email": "researcher@example.org",
            "full_name": "Duplicate",
            "password": "Password123!",
        },
    )
    assert dup.status_code == 409

    # Wrong password -> 401
    bad_login = client.post(
        "/api/v1/auth/login",
        json={"email": "researcher@example.org", "password": "WrongPassword!"},
    )
    assert bad_login.status_code == 401

    # Valid login -> 200
    login = client.post(
        "/api/v1/auth/login",
        json={"email": "researcher@example.org", "password": "Password123!"},
    )
    assert login.status_code == 200
    token = login.json()["access_token"]

    # Protected /me without token -> 401
    assert client.get("/api/v1/auth/me").status_code == 401

    # Protected /me with valid Bearer JWT -> 200
    me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["email"] == "researcher@example.org"

    # Expired token -> 401
    expired = create_access_token(
        subject="1",
        role="researcher",
        expires_delta=timedelta(seconds=-5),
    )
    assert client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {expired}"}).status_code == 401

    # RBAC guard denies researcher on admin-only route -> 403
    rbac = client.get("/api/v1/_test_admin_only", headers={"Authorization": f"Bearer {token}"})
    assert rbac.status_code == 403

    # Verify AuditLog rows created
    with factory() as db:
        events = [row.event_type for row in db.query(AuditLog).all()]
        assert "AUTH_REGISTER" in events
        assert "AUTH_LOGIN_FAILED" in events
        assert "AUTH_LOGIN_SUCCESS" in events


def test_sliding_window_rate_limiter_enforces_429():
    from fastapi import HTTPException

    limiter = SlidingWindowRateLimiter(max_requests=2, window_seconds=60)
    limiter.check("client-1")
    limiter.check("client-1")
    try:
        limiter.check("client-1")
        raise AssertionError("Expected 429 HTTPException")
    except HTTPException as exc:
        assert exc.status_code == 429
