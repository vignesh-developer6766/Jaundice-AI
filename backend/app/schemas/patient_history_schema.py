"""Pydantic schemas for coded Patient profiles, longitudinal Assessments, and History trends."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator

from backend.app.schemas.patient_schema import ModelKey, PatientInput


class PatientCreateRequest(BaseModel):
    """Create a coded (non-PII) patient profile."""

    model_config = ConfigDict(str_strip_whitespace=True)

    patient_code: str = Field(
        ...,
        min_length=3,
        max_length=64,
        pattern=r"^[A-Za-z0-9_-]+$",
        description="Coded study/patient identifier (letters, digits, dashes, underscores only).",
    )
    display_label: str = Field(..., min_length=2, max_length=160)
    age: int | None = Field(default=None, gt=0, le=120)
    gender: str | None = Field(default=None)
    notes: str | None = Field(default=None, max_length=500)

    @field_validator("patient_code")
    @classmethod
    def normalize_code(cls, value: str) -> str:
        return value.strip().upper()

    @field_validator("gender")
    @classmethod
    def validate_optional_gender(cls, value: str | None) -> str | None:
        if value is None or value.strip() == "":
            return None
        normalized = value.strip().title()
        if normalized not in ("Male", "Female"):
            raise ValueError("Gender must be Male or Female.")
        return normalized


class PatientSummaryResponse(BaseModel):
    """Patient metadata summary without raw hospital PII."""

    id: int
    patient_code: str
    display_label: str
    age: int | None = None
    gender: str | None = None
    notes: str | None = None
    assessment_count: int
    created_at: datetime


class AssessmentRecordCreateRequest(PatientInput):
    """10-feature ILPD assessment saved under a coded patient profile."""

    model_key: ModelKey = "hybrid_ensemble"


class SavedPredictionSummary(BaseModel):
    """Persisted model prediction summary attached to an assessment."""

    id: int
    predicted_class: int
    class_label: str
    class_1_probability: float
    experimental_band: str
    model_key: str
    model_version: str
    response_time_ms: float | None = None
    shap_top_drivers: list[dict[str, Any]] = []
    created_at: datetime


class SavedAssessmentResponse(BaseModel):
    """Persisted 10-feature ILPD lab assessment with linked predictions."""

    id: int
    patient_id: int
    age: int
    gender: str
    total_bilirubin: float
    direct_bilirubin: float
    alkaline_phosphotase: float
    sgpt: float
    sgot: float
    total_proteins: float
    albumin: float
    ag_ratio: float
    assessed_at: datetime
    predictions: list[SavedPredictionSummary] = []


class PatientHistoryPoint(BaseModel):
    """One timestamped measurement point for longitudinal comparison charts."""

    assessment_id: int
    assessed_at: datetime
    total_bilirubin: float
    direct_bilirubin: float
    sgpt: float
    sgot: float
    albumin: float
    class_1_probability: float | None = None


class PatientHistoryResponse(BaseModel):
    """Full longitudinal profile, saved assessments, and lab trend series."""

    patient: PatientSummaryResponse
    assessments: list[SavedAssessmentResponse]
    trend_series: list[PatientHistoryPoint]
    disclaimer: str
