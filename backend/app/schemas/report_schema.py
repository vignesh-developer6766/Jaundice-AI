"""Pydantic schemas for server-side experimental PDF report generation (Module 8)."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from backend.app.schemas.patient_schema import ModelKey, PatientInput


class PdfReportRequest(BaseModel):
    """Request payload for POST /api/v1/reports/generate."""

    model_config = ConfigDict(str_strip_whitespace=True)

    patient_inputs: PatientInput | None = Field(
        default=None,
        description="10 ILPD lab inputs (required unless assessment_id is provided).",
    )
    assessment_id: int | None = Field(
        default=None,
        gt=0,
        description="Optional persisted Assessment ID (requires authenticated owner).",
    )
    model_key: ModelKey = "hybrid_ensemble"
    include_shap: bool = True
    shap_contributions: list[dict[str, Any]] | None = None
    patient_code: str | None = Field(default=None, max_length=64)
    eye_analysis_summary: str | None = Field(default=None, max_length=600)
    notes: str | None = Field(default=None, max_length=4000)
