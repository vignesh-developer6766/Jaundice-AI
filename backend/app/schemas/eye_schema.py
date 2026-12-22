"""Pydantic response schemas for Experimental Eye Image (Sclera) Analysis (Module 6)."""

from __future__ import annotations

from pydantic import BaseModel


class EyeQualityReport(BaseModel):
    """Image validation & ambient lighting telemetry."""

    image_format: str
    width: int
    height: int
    file_size_bytes: int
    mean_luminance: float
    lighting_assessment: str
    warnings: list[str]


class ScleraRoiReport(BaseModel):
    """Descriptive high-luminance sclera candidate region metrics."""

    roi_candidate_fraction: float
    mean_rgb: list[float]
    yellow_to_blue_ratio_proxy: float
    roi_note: str


class EyeAnalysisStatusResponse(BaseModel):
    """Honest readiness status for GET /api/v1/eye-analysis/status."""

    trained_model_available: bool
    model_architecture: str
    dataset_status: str
    experimental_status: str


class EyeAnalysisResponse(BaseModel):
    """Response payload for POST /api/v1/eye-analysis."""

    experimental_status: str
    trained_model_available: bool
    predicted_class: str | None = None
    confidence: float | None = None
    model_architecture: str
    dataset_status: str
    quality_report: EyeQualityReport
    sclera_roi_report: ScleraRoiReport
    disclaimer: str
