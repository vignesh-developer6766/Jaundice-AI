"""Business logic for coded patient profiles, longitudinal assessment persistence, and CSV export."""

from __future__ import annotations

import csv
import io
import json
import time

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from backend.app.models.entities import Assessment, AuditLog, ModelVersion, Patient, Prediction, User
from backend.app.schemas.patient_history_schema import (
    AssessmentRecordCreateRequest,
    PatientCreateRequest,
    PatientHistoryPoint,
    PatientHistoryResponse,
    PatientSummaryResponse,
    SavedAssessmentResponse,
    SavedPredictionSummary,
)
from backend.app.services.model_loader import ModelRegistry
from backend.app.services.prediction_service import PREDICTION_DISCLAIMER, PredictionService
from backend.app.services.shap_service import ShapExplainabilityService


def _csv_safe(value: object) -> str:
    """Neutralize CSV spreadsheet formula injection (=, +, -, @) on string values."""
    text = str(value if value is not None else "")
    if text and text[0] in ("=", "+", "-", "@"):
        return "'" + text
    return text


def _ensure_patient_access(db: Session, current_user: User, patient_id: int) -> Patient:
    patient = db.get(Patient, patient_id)
    if patient is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Patient profile not found.",
        )
    if patient.user_id != current_user.id and current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to access this patient profile.",
        )
    return patient


def _patient_summary(db: Session, patient: Patient) -> PatientSummaryResponse:
    count = (
        db.query(Assessment)
        .filter(Assessment.patient_id == patient.id)
        .count()
    )
    return PatientSummaryResponse(
        id=patient.id,
        patient_code=patient.patient_code,
        display_label=patient.display_label,
        age=patient.age,
        gender=patient.gender,
        notes=patient.notes,
        assessment_count=int(count),
        created_at=patient.created_at,
    )


def _assessment_to_response(assessment: Assessment) -> SavedAssessmentResponse:
    preds: list[SavedPredictionSummary] = []
    for pred in assessment.predictions:
        mv = pred.model_version_ref
        shap_drivers: list[dict] = []
        if pred.shap_summary_json:
            try:
                shap_drivers = json.loads(pred.shap_summary_json)
            except Exception:
                shap_drivers = []
        preds.append(
            SavedPredictionSummary(
                id=pred.id,
                predicted_class=pred.predicted_class,
                class_label=pred.class_label,
                class_1_probability=pred.class_1_probability,
                experimental_band=pred.experimental_band,
                model_key=mv.model_key if mv else "hybrid_ensemble",
                model_version=mv.version if mv else "2.0.0-hybrid-research",
                response_time_ms=pred.response_time_ms,
                shap_top_drivers=shap_drivers,
                created_at=pred.created_at,
            )
        )

    return SavedAssessmentResponse(
        id=assessment.id,
        patient_id=assessment.patient_id,
        age=assessment.age,
        gender=assessment.gender,
        total_bilirubin=assessment.total_bilirubin,
        direct_bilirubin=assessment.direct_bilirubin,
        alkaline_phosphotase=assessment.alkaline_phosphotase,
        sgpt=assessment.sgpt,
        sgot=assessment.sgot,
        total_proteins=assessment.total_proteins,
        albumin=assessment.albumin,
        ag_ratio=assessment.ag_ratio,
        assessed_at=assessment.assessed_at,
        predictions=preds,
    )


class PatientHistoryService:
    """CRUD and assessment persistence service enforcing per-user RBAC ownership."""

    @staticmethod
    def create_patient(
        db: Session,
        current_user: User,
        payload: PatientCreateRequest,
    ) -> PatientSummaryResponse:
        existing = (
            db.query(Patient)
            .filter(Patient.patient_code == payload.patient_code)
            .first()
        )
        if existing is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Patient code '{payload.patient_code}' already exists.",
            )

        patient = Patient(
            user_id=current_user.id,
            patient_code=payload.patient_code,
            display_label=payload.display_label,
            age=payload.age,
            gender=payload.gender,
            notes=payload.notes,
        )
        db.add(patient)
        db.commit()
        db.refresh(patient)

        db.add(
            AuditLog(
                user_id=current_user.id,
                event_type="PATIENT_CREATED",
                resource=f"/api/v1/patients/{patient.id}",
                status_code=201,
                detail=f"Created coded profile {patient.patient_code}",
            )
        )
        db.commit()
        return _patient_summary(db, patient)

    @staticmethod
    def list_patients(
        db: Session,
        current_user: User,
        *,
        search: str | None = None,
    ) -> list[PatientSummaryResponse]:
        query = db.query(Patient)
        if current_user.role != "admin":
            query = query.filter(Patient.user_id == current_user.id)
        if search and search.strip():
            pattern = f"%{search.strip()}%"
            query = query.filter(
                Patient.patient_code.ilike(pattern) | Patient.display_label.ilike(pattern)
            )
        patients = query.order_by(Patient.created_at.desc()).all()
        return [_patient_summary(db, p) for p in patients]

    @staticmethod
    def record_assessment(
        db: Session,
        current_user: User,
        patient_id: int,
        payload: AssessmentRecordCreateRequest,
        registry: ModelRegistry,
    ) -> SavedAssessmentResponse:
        patient = _ensure_patient_access(db, current_user, patient_id)

        started = time.perf_counter()
        pred_service = PredictionService(registry)
        pred_res = pred_service.predict(payload, model_key=payload.model_key)
        elapsed_ms = round((time.perf_counter() - started) * 1000.0, 2)

        top_shap: list[dict] = []
        if registry.shap_ready():
            try:
                shap_res = ShapExplainabilityService(registry).explain_patient(payload)
                top_shap = [item.model_dump() for item in shap_res.feature_contributions[:5]]
            except Exception:
                top_shap = []

        assessment = Assessment(
            patient_id=patient.id,
            created_by_user_id=current_user.id,
            age=payload.age,
            gender=payload.gender,
            total_bilirubin=float(payload.total_bilirubin),
            direct_bilirubin=float(payload.direct_bilirubin),
            alkaline_phosphotase=float(payload.alkaline_phosphotase),
            sgpt=float(payload.sgpt),
            sgot=float(payload.sgot),
            total_proteins=float(payload.total_proteins),
            albumin=float(payload.albumin),
            ag_ratio=float(payload.ag_ratio),
        )
        db.add(assessment)
        db.commit()
        db.refresh(assessment)

        mv = (
            db.query(ModelVersion)
            .filter(ModelVersion.model_key == payload.model_key)
            .first()
        )
        pred_row = Prediction(
            assessment_id=assessment.id,
            model_version_id=mv.id if mv else None,
            predicted_class=pred_res.predicted_class,
            class_label=pred_res.class_label,
            class_1_probability=pred_res.class_1_probability,
            experimental_band=pred_res.experimental_risk_band,
            response_time_ms=elapsed_ms,
            shap_summary_json=json.dumps(top_shap) if top_shap else None,
        )
        db.add(pred_row)
        db.add(
            AuditLog(
                user_id=current_user.id,
                event_type="ASSESSMENT_RECORDED",
                resource=f"/api/v1/patients/{patient.id}/assessments",
                status_code=201,
                detail=f"Recorded assessment id={assessment.id} model={payload.model_key}",
            )
        )
        db.commit()
        db.refresh(assessment)
        return _assessment_to_response(assessment)

    @staticmethod
    def get_history(
        db: Session,
        current_user: User,
        patient_id: int,
    ) -> PatientHistoryResponse:
        patient = _ensure_patient_access(db, current_user, patient_id)
        assessments = (
            db.query(Assessment)
            .filter(Assessment.patient_id == patient.id)
            .order_by(Assessment.assessed_at.asc(), Assessment.id.asc())
            .all()
        )

        saved_list = [_assessment_to_response(a) for a in assessments]
        trend = [
            PatientHistoryPoint(
                assessment_id=a.id,
                assessed_at=a.assessed_at,
                total_bilirubin=a.total_bilirubin,
                direct_bilirubin=a.direct_bilirubin,
                sgpt=a.sgpt,
                sgot=a.sgot,
                albumin=a.albumin,
                class_1_probability=(
                    a.predictions[-1].class_1_probability if a.predictions else None
                ),
            )
            for a in saved_list
        ]

        return PatientHistoryResponse(
            patient=_patient_summary(db, patient),
            assessments=list(reversed(saved_list)),
            trend_series=trend,
            disclaimer=PREDICTION_DISCLAIMER,
        )

    @staticmethod
    def export_csv(
        db: Session,
        current_user: User,
        patient_id: int,
    ) -> tuple[str, str]:
        history = PatientHistoryService.get_history(db, current_user, patient_id)
        buffer = io.StringIO()
        writer = csv.writer(buffer)
        writer.writerow([
            "patient_code",
            "assessment_id",
            "assessed_at_utc",
            "Age",
            "Gender",
            "TB",
            "DB",
            "Alkphos",
            "Sgpt",
            "Sgot",
            "TP",
            "ALB",
            "A/G Ratio",
            "predicted_class",
            "class_1_probability",
            "experimental_band",
            "model_key",
        ])

        for item in history.assessments:
            pred = item.predictions[-1] if item.predictions else None
            writer.writerow([
                _csv_safe(history.patient.patient_code),
                item.id,
                _csv_safe(item.assessed_at.isoformat()),
                item.age,
                _csv_safe(item.gender),
                item.total_bilirubin,
                item.direct_bilirubin,
                item.alkaline_phosphotase,
                item.sgpt,
                item.sgot,
                item.total_proteins,
                item.albumin,
                item.ag_ratio,
                pred.predicted_class if pred else "",
                pred.class_1_probability if pred else "",
                _csv_safe(pred.experimental_band) if pred else "",
                _csv_safe(pred.model_key) if pred else "",
            ])

        filename = f"{history.patient.patient_code}_history.csv"
        return filename, buffer.getvalue()
