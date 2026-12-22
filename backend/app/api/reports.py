"""PDF Report Generation route (POST /api/v1/reports/generate) in Module 8."""

from __future__ import annotations

import logging

from fastapi import APIRouter, Depends, HTTPException, Response, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from backend.app.core.security import decode_access_token
from backend.app.database.session import get_db
from backend.app.models.entities import Assessment, AuditLog, GeneratedReport, Patient, User
from backend.app.schemas.patient_schema import PatientInput
from backend.app.schemas.report_schema import PdfReportRequest
from backend.app.services.model_loader import ModelRegistry, get_model_registry
from backend.app.services.prediction_service import (
    ModelUnavailableError,
    PREDICTION_DISCLAIMER,
    PredictionService,
)
from backend.app.services.report_service import build_research_pdf_report
from backend.app.services.shap_service import ShapExplainabilityService

logger = logging.getLogger("jaundice_ai.reports")

router = APIRouter(prefix="/api/v1/reports", tags=["Medical Reports"])

_optional_bearer = HTTPBearer(auto_error=False)


def _get_optional_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_optional_bearer),
    db: Session = Depends(get_db),
) -> User | None:
    if credentials is None or credentials.scheme.lower() != "bearer":
        return None
    payload = decode_access_token(credentials.credentials)
    try:
        user_id = int(str(payload.get("sub")))
    except (TypeError, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication subject.",
        ) from exc
    user = db.get(User, user_id)
    if user is None or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User account is inactive or missing.",
        )
    return user


@router.post("/generate")
def generate_pdf_report(
    payload: PdfReportRequest,
    current_user: User | None = Depends(_get_optional_user),
    db: Session = Depends(get_db),
    registry: ModelRegistry = Depends(get_model_registry),
) -> Response:
    """Generate and stream a downloadable non-diagnostic PDF research assessment report."""
    patient_input: PatientInput | None = payload.patient_inputs
    patient_code = payload.patient_code
    assessed_at_iso: str | None = None
    linked_assessment: Assessment | None = None

    if payload.assessment_id is not None:
        if current_user is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Authentication is required to export saved assessment reports.",
            )
        linked_assessment = db.get(Assessment, payload.assessment_id)
        if linked_assessment is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Assessment record not found.",
            )
        pat = db.get(Patient, linked_assessment.patient_id)
        if pat is None or (pat.user_id != current_user.id and current_user.role != "admin"):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not authorized to generate a report for this assessment.",
            )
        patient_code = pat.patient_code
        assessed_at_iso = linked_assessment.assessed_at.strftime("%Y-%m-%d %H:%M:%S UTC")
        patient_input = PatientInput(
            age=linked_assessment.age,
            gender=linked_assessment.gender,
            total_bilirubin=linked_assessment.total_bilirubin,
            direct_bilirubin=linked_assessment.direct_bilirubin,
            alkaline_phosphotase=linked_assessment.alkaline_phosphotase,
            sgpt=linked_assessment.sgpt,
            sgot=linked_assessment.sgot,
            total_proteins=linked_assessment.total_proteins,
            albumin=linked_assessment.albumin,
            ag_ratio=linked_assessment.ag_ratio,
        )

    if patient_input is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Either patient_inputs or assessment_id must be provided.",
        )

    try:
        pred = PredictionService(registry).predict(patient_input, model_key=payload.model_key)
    except ModelUnavailableError as exc:
        raise HTTPException(
            status_code=503,
            detail="ML model pipeline is temporarily unavailable for report generation.",
        ) from exc

    shap_rows = payload.shap_contributions
    if payload.include_shap and not shap_rows and registry.shap_ready():
        try:
            shap_res = ShapExplainabilityService(registry).explain_patient(patient_input)
            shap_rows = [item.model_dump() for item in shap_res.feature_contributions]
        except Exception:
            shap_rows = None

    report_uuid, pdf_bytes = build_research_pdf_report(
        patient=patient_input,
        predicted_class=pred.predicted_class,
        class_label=pred.class_label,
        class_1_probability=pred.class_1_probability,
        experimental_risk_band=pred.experimental_risk_band,
        model_key=pred.model_key,
        model_version=pred.model_version,
        disclaimer=PREDICTION_DISCLAIMER,
        shap_contributions=shap_rows if payload.include_shap else None,
        eye_analysis_summary=payload.eye_analysis_summary,
        patient_code=patient_code,
        notes=payload.notes,
        assessed_at_iso=assessed_at_iso,
    )

    if linked_assessment is not None and current_user is not None:
        db.add(
            GeneratedReport(
                report_uuid=report_uuid,
                assessment_id=linked_assessment.id,
                generated_by_user_id=current_user.id,
                title=f"ILPD Research Report ({patient_code or 'Session'})",
            )
        )
        db.add(
            AuditLog(
                user_id=current_user.id,
                event_type="REPORT_GENERATED",
                resource=f"/api/v1/reports/generate",
                status_code=200,
                detail=f"Generated report_uuid={report_uuid}",
            )
        )
        db.commit()

    filename = f"jaundice_ai_report_{report_uuid[:8]}.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "X-Report-Id": report_uuid,
        },
    )
