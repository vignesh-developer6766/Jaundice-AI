"""Admin RBAC system overview & audit log route (GET /api/v1/admin/overview)."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from backend.app.core.security import require_roles
from backend.app.database.session import check_db_connectivity, get_db
from backend.app.models.entities import (
    Assessment,
    AuditLog,
    GeneratedReport,
    ModelVersion,
    Patient,
    Prediction,
    User,
)
from backend.app.services.model_loader import ModelRegistry, get_model_registry
from backend.app.services.monitoring_service import monitoring_service

router = APIRouter(prefix="/api/v1/admin", tags=["Admin"])


class AdminAuditItem(BaseModel):
    """Non-PII security/operational audit record."""

    id: int
    event_type: str
    resource: str
    status_code: int
    detail: str
    created_at: str


class AdminOverviewResponse(BaseModel):
    """Admin-only operational metrics, table counts, and audit log slice."""

    admin_email: str
    database_connected: bool
    table_counts: dict[str, int]
    monitoring: dict[str, Any]
    recent_audit_logs: list[AdminAuditItem]


@router.get("/overview", response_model=AdminOverviewResponse)
def admin_system_overview(
    current_admin: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
    registry: ModelRegistry = Depends(get_model_registry),
) -> AdminOverviewResponse:
    """Return database entity counts, model telemetry, and non-PII audit logs for admins."""
    db_ok = check_db_connectivity(db)
    counts = {
        "users": int(db.query(User).count()),
        "patients": int(db.query(Patient).count()),
        "assessments": int(db.query(Assessment).count()),
        "predictions": int(db.query(Prediction).count()),
        "model_versions": int(db.query(ModelVersion).count()),
        "generated_reports": int(db.query(GeneratedReport).count()),
        "audit_logs": int(db.query(AuditLog).count()),
    }
    recent_logs = (
        db.query(AuditLog)
        .order_by(AuditLog.created_at.desc(), AuditLog.id.desc())
        .limit(15)
        .all()
    )
    snap = monitoring_service.snapshot(
        registry=registry,
        database_connected=db_ok,
        registered_model_rows=counts["model_versions"],
    )

    return AdminOverviewResponse(
        admin_email=current_admin.email,
        database_connected=db_ok,
        table_counts=counts,
        monitoring=snap,
        recent_audit_logs=[
            AdminAuditItem(
                id=row.id,
                event_type=row.event_type,
                resource=row.resource,
                status_code=row.status_code,
                detail=row.detail,
                created_at=row.created_at.isoformat(),
            )
            for row in recent_logs
        ],
    )
