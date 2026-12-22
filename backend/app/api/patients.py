"""Authenticated Patient History & Longitudinal Assessment routes (/api/v1/patients/*)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from backend.app.core.security import get_current_user
from backend.app.database.session import get_db
from backend.app.models.entities import User
from backend.app.schemas.patient_history_schema import (
    AssessmentRecordCreateRequest,
    PatientCreateRequest,
    PatientHistoryResponse,
    PatientSummaryResponse,
    SavedAssessmentResponse,
)
from backend.app.services.model_loader import ModelRegistry, get_model_registry
from backend.app.services.patient_history_service import PatientHistoryService
from backend.app.services.prediction_service import ModelUnavailableError

router = APIRouter(prefix="/api/v1/patients", tags=["Patient History"])


@router.post("", response_model=PatientSummaryResponse, status_code=status.HTTP_201_CREATED)
def create_patient_profile(
    payload: PatientCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PatientSummaryResponse:
    """Create a coded patient profile owned by the authenticated user."""
    return PatientHistoryService.create_patient(db, current_user, payload)


@router.get("", response_model=list[PatientSummaryResponse])
def list_patient_profiles(
    search: str | None = Query(default=None, description="Filter by patient_code or label."),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[PatientSummaryResponse]:
    """List coded patient profiles visible to the authenticated user."""
    return PatientHistoryService.list_patients(db, current_user, search=search)


@router.post(
    "/{patient_id}/assessments",
    response_model=SavedAssessmentResponse,
    status_code=status.HTTP_201_CREATED,
)
def record_patient_assessment(
    patient_id: int,
    payload: AssessmentRecordCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    registry: ModelRegistry = Depends(get_model_registry),
) -> SavedAssessmentResponse:
    """Run live ML + SHAP evaluation and persist the assessment under patient_id."""
    try:
        return PatientHistoryService.record_assessment(
            db, current_user, patient_id, payload, registry
        )
    except ModelUnavailableError as exc:
        raise HTTPException(
            status_code=503,
            detail="Requested ML model pipeline is temporarily unavailable.",
        ) from exc


@router.get("/{patient_id}/history", response_model=PatientHistoryResponse)
def get_patient_history(
    patient_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PatientHistoryResponse:
    """Retrieve patient profile, chronological assessments, and longitudinal lab trends."""
    return PatientHistoryService.get_history(db, current_user, patient_id)


@router.get("/{patient_id}/export.csv")
def export_patient_history_csv(
    patient_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    """Download coded patient assessment history as an injection-safe CSV attachment."""
    filename, content = PatientHistoryService.export_csv(db, current_user, patient_id)
    return Response(
        content=content,
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
