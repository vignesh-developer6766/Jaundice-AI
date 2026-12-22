"""FastAPI routes for Experimental Eye Image (Sclera) Analysis (Module 6)."""

from __future__ import annotations

from fastapi import APIRouter, File, HTTPException, UploadFile

from backend.app.schemas.eye_schema import EyeAnalysisResponse, EyeAnalysisStatusResponse
from computer_vision.src.sclera_pipeline import (
    EyeImageValidationError,
    analyze_eye_image,
    get_cv_model_status,
)

router = APIRouter(prefix="/api/v1/eye-analysis", tags=["Eye Image Analysis (Experimental)"])


@router.get("/status", response_model=EyeAnalysisStatusResponse)
def eye_analysis_status() -> EyeAnalysisStatusResponse:
    """Report honest readiness state of the experimental sclera CV module."""
    return EyeAnalysisStatusResponse(**get_cv_model_status())


@router.post("", response_model=EyeAnalysisResponse)
async def analyze_eye_upload(
    file: UploadFile = File(..., description="Eye image (JPEG, PNG, or WEBP <= 8 MB)."),
) -> EyeAnalysisResponse:
    """Validate uploaded eye photo quality, isolate bright sclera ROI, and check CV model gate."""
    raw_bytes = await file.read()
    try:
        result = analyze_eye_image(raw_bytes)
    except EyeImageValidationError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    return EyeAnalysisResponse(**result)
