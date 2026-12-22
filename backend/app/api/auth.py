"""Authentication API routes (/api/v1/auth/register, /login, /me) with RBAC & rate limiting."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from backend.app.core.config import AppSettings
from backend.app.core.security import (
    SlidingWindowRateLimiter,
    create_access_token,
    get_current_user,
    hash_password,
    verify_password,
)
from backend.app.database.session import get_db
from backend.app.models.entities import AuditLog, User
from backend.app.schemas.auth_schema import (
    AuthTokenResponse,
    UserLoginRequest,
    UserRegisterRequest,
    UserSummary,
)

router = APIRouter(prefix="/api/v1/auth", tags=["Authentication"])

auth_rate_limiter = SlidingWindowRateLimiter(max_requests=25, window_seconds=60)


def _to_user_summary(user: User) -> UserSummary:
    return UserSummary(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        role=user.role,
        is_active=user.is_active,
        created_at=user.created_at,
    )


def _record_audit(
    db: Session,
    *,
    user_id: int | None,
    event_type: str,
    resource: str,
    status_code: int,
    detail: str,
) -> None:
    db.add(
        AuditLog(
            user_id=user_id,
            event_type=event_type,
            resource=resource,
            status_code=status_code,
            detail=detail[:250],
        )
    )
    db.commit()


@router.post(
    "/register",
    response_model=AuthTokenResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(auth_rate_limiter.dependency("auth_register"))],
)
def register_user(
    payload: UserRegisterRequest,
    db: Session = Depends(get_db),
) -> AuthTokenResponse:
    """Register a new researcher or clinician account (never permits self-assigned admin)."""
    existing = db.query(User).filter(User.email == payload.email).first()
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    user = User(
        email=payload.email,
        full_name=payload.full_name,
        hashed_password=hash_password(payload.password),
        role=payload.requested_role,
        is_active=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    _record_audit(
        db,
        user_id=user.id,
        event_type="AUTH_REGISTER",
        resource="/api/v1/auth/register",
        status_code=201,
        detail=f"Registered role={user.role}",
    )

    settings = AppSettings()
    token = create_access_token(subject=str(user.id), role=user.role, settings=settings)
    return AuthTokenResponse(
        access_token=token,
        expires_in_minutes=settings.access_token_expire_minutes,
        user=_to_user_summary(user),
    )


@router.post(
    "/login",
    response_model=AuthTokenResponse,
    dependencies=[Depends(auth_rate_limiter.dependency("auth_login"))],
)
def login_user(
    payload: UserLoginRequest,
    db: Session = Depends(get_db),
) -> AuthTokenResponse:
    """Authenticate an existing active user and return a signed Bearer JWT."""
    user = db.query(User).filter(User.email == payload.email).first()
    if user is None or not verify_password(payload.password, user.hashed_password):
        _record_audit(
            db,
            user_id=user.id if user else None,
            event_type="AUTH_LOGIN_FAILED",
            resource="/api/v1/auth/login",
            status_code=401,
            detail="Invalid credentials attempt",
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is inactive.",
        )

    _record_audit(
        db,
        user_id=user.id,
        event_type="AUTH_LOGIN_SUCCESS",
        resource="/api/v1/auth/login",
        status_code=200,
        detail="Authenticated session issued",
    )

    settings = AppSettings()
    token = create_access_token(subject=str(user.id), role=user.role, settings=settings)
    return AuthTokenResponse(
        access_token=token,
        expires_in_minutes=settings.access_token_expire_minutes,
        user=_to_user_summary(user),
    )


@router.get("/me", response_model=UserSummary)
def get_authenticated_profile(
    current_user: User = Depends(get_current_user),
) -> UserSummary:
    """Return the authenticated user's profile."""
    return _to_user_summary(current_user)
