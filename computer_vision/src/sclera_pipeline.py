"""Experimental sclera image validation, quality telemetry, and ROI pipeline (Module 6).

Targets the exposed sclera (excluding dark iris/pupil cores) without claiming
clinical jaundice diagnosis or numeric serum bilirubin (mg/dL) estimation.
"""

from __future__ import annotations

from dataclasses import dataclass
import io
import json
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, UnidentifiedImageError

ALLOWED_IMAGE_FORMATS = {"JPEG", "PNG", "WEBP"}
MIN_WIDTH_PX = 128
MIN_HEIGHT_PX = 128
MAX_FILE_BYTES = 8 * 1024 * 1024
DARK_LUMA_THRESHOLD = 45.0
BRIGHT_LUMA_THRESHOLD = 235.0

MODELS_DIR = Path(__file__).resolve().parent.parent / "models"
MODEL_METADATA_PATH = MODELS_DIR / "sclera_classifier_metadata.json"


class EyeImageValidationError(ValueError):
    """Raised when uploaded file is corrupt, unsupported, oversized, or too low resolution."""

    def __init__(self, code: str, message: str, status_code: int = 422) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code


@dataclass(frozen=True)
class EyeQualityResult:
    """Image validation & lighting telemetry summary."""

    image_format: str
    width: int
    height: int
    file_size_bytes: int
    mean_luminance: float
    lighting_assessment: str
    warnings: list[str]


@dataclass(frozen=True)
class ScleraRoiResult:
    """Descriptive high-luminance sclera candidate region metrics (non-diagnostic)."""

    roi_candidate_fraction: float
    mean_rgb: tuple[float, float, float]
    yellow_to_blue_ratio_proxy: float
    roi_note: str


def get_cv_model_status(models_dir: Path | None = None) -> dict[str, Any]:
    """Check whether an audited, trained sclera checkpoint is registered."""
    target_dir = models_dir or MODELS_DIR
    meta_file = target_dir / "sclera_classifier_metadata.json"
    if not meta_file.is_file():
        return {
            "trained_model_available": False,
            "model_architecture": "MobileNetV2 / EfficientNet-B0 (Transfer Learning Template — Untrained)",
            "dataset_status": "No licensed clinical sclera dataset bundled yet; see computer_vision/datasets/ACQUISITION_AND_ANNOTATION_PLAN.md",
            "experimental_status": "experimental_model_not_trained",
        }
    try:
        data = json.loads(meta_file.read_text(encoding="utf-8"))
        return {
            "trained_model_available": bool(data.get("trained_model_available", False)),
            "model_architecture": str(data.get("model_architecture", "Unknown")),
            "dataset_status": str(data.get("dataset_status", "Verified")),
            "experimental_status": str(data.get("experimental_status", "ready")),
        }
    except Exception:
        return {
            "trained_model_available": False,
            "model_architecture": "Invalid metadata",
            "dataset_status": "Metadata unreadable",
            "experimental_status": "experimental_model_not_trained",
        }


def validate_uploaded_eye_image(raw_bytes: bytes) -> tuple[Image.Image, EyeQualityResult]:
    """Validate format, integrity, dimensions, and ambient lighting of uploaded image."""
    size = len(raw_bytes)
    if size == 0:
        raise EyeImageValidationError("empty_file", "Uploaded image file is empty.")
    if size > MAX_FILE_BYTES:
        raise EyeImageValidationError(
            "file_too_large",
            f"Uploaded file exceeds maximum allowed size of {MAX_FILE_BYTES // (1024 * 1024)} MB.",
            status_code=413,
        )

    try:
        probe = Image.open(io.BytesIO(raw_bytes))
        img_format = (probe.format or "").upper()
        probe.verify()
    except (UnidentifiedImageError, OSError, SyntaxError) as exc:
        raise EyeImageValidationError(
            "corrupted_image",
            "Uploaded file could not be decoded as a valid image.",
        ) from exc

    if img_format not in ALLOWED_IMAGE_FORMATS:
        raise EyeImageValidationError(
            "unsupported_format",
            f"Unsupported image format '{img_format or 'unknown'}'. Upload JPEG, PNG, or WEBP.",
        )

    # Re-open cleanly after verify() and convert to RGB
    try:
        rgb_img = Image.open(io.BytesIO(raw_bytes)).convert("RGB")
    except Exception as exc:
        raise EyeImageValidationError(
            "corrupted_image",
            "Uploaded image pixel data is unreadable or truncated.",
        ) from exc

    width, height = rgb_img.size
    if width < MIN_WIDTH_PX or height < MIN_HEIGHT_PX:
        raise EyeImageValidationError(
            "low_resolution",
            f"Image resolution ({width}x{height}) is below minimum {MIN_WIDTH_PX}x{MIN_HEIGHT_PX} px.",
        )

    arr = np.asarray(rgb_img, dtype=np.float32)
    luma = 0.2126 * arr[:, :, 0] + 0.7152 * arr[:, :, 1] + 0.0722 * arr[:, :, 2]
    mean_luma = round(float(np.mean(luma)), 2)

    warnings: list[str] = []
    if mean_luma < DARK_LUMA_THRESHOLD:
        lighting = "Too dark / underexposed"
        warnings.append(
            "Image appears severely underexposed; dark lighting hides scleral color accuracy."
        )
    elif mean_luma > BRIGHT_LUMA_THRESHOLD:
        lighting = "Overexposed / glare"
        warnings.append(
            "Image appears washed out or overexposed; specular glare degrades sclera metrics."
        )
    else:
        lighting = "Acceptable ambient brightness (uncalibrated)"
        warnings.append(
            "Camera white balance and ambient light are uncalibrated; results cannot measure bilirubin."
        )

    return rgb_img, EyeQualityResult(
        image_format=img_format,
        width=width,
        height=height,
        file_size_bytes=size,
        mean_luminance=mean_luma,
        lighting_assessment=lighting,
        warnings=warnings,
    )


def extract_sclera_roi_metrics(rgb_img: Image.Image) -> ScleraRoiResult:
    """Heuristically isolate bright, non-iris eye pixels in the central horizontal band.

    Note: Without clinical pixel segmentation + white balance calibration, this provides
    descriptive image-quality telemetry ONLY—never diagnostic jaundice classification.
    """
    arr = np.asarray(rgb_img, dtype=np.float32)
    h, w, _ = arr.shape

    # Crop central eye strip (middle 60% vertically, middle 80% horizontally)
    y0, y1 = int(h * 0.20), int(h * 0.80)
    x0, x1 = int(w * 0.10), int(w * 0.90)
    crop = arr[y0:y1, x0:x1]

    r = crop[:, :, 0]
    g = crop[:, :, 1]
    b = crop[:, :, 2]
    luma = 0.2126 * r + 0.7152 * g + 0.0722 * b

    # Sclera candidate mask excludes dark pupil/iris & shadows (luma >= 115) and pure flash glare
    sclera_mask = (luma >= 115.0) & (luma <= 248.0) & (r >= 95.0) & (g >= 90.0)
    fraction = float(np.mean(sclera_mask))

    if int(np.sum(sclera_mask)) == 0:
        return ScleraRoiResult(
            roi_candidate_fraction=0.0,
            mean_rgb=(0.0, 0.0, 0.0),
            yellow_to_blue_ratio_proxy=0.0,
            roi_note=(
                "No bright sclera-candidate pixels detected above luma threshold; "
                "ensure even lighting and clear eye visibility."
            ),
        )

    mean_r = round(float(np.mean(r[sclera_mask])), 2)
    mean_g = round(float(np.mean(g[sclera_mask])), 2)
    mean_b = round(float(np.mean(b[sclera_mask])), 2)
    yb_ratio = round(float(((mean_r + mean_g) / 2.0) / max(mean_b, 1.0)), 3)

    return ScleraRoiResult(
        roi_candidate_fraction=round(fraction, 4),
        mean_rgb=(mean_r, mean_g, mean_b),
        yellow_to_blue_ratio_proxy=yb_ratio,
        roi_note=(
            "Descriptive RGB/yellow-to-blue proxy over bright central ocular pixels (dark iris "
            "pixels excluded). Uncalibrated for clinical bilirubin estimation."
        ),
    )


def analyze_eye_image(raw_bytes: bytes, models_dir: Path | None = None) -> dict[str, Any]:
    """Run validation, sclera ROI extraction, and check trained CV model gate."""
    rgb_img, quality = validate_uploaded_eye_image(raw_bytes)
    roi = extract_sclera_roi_metrics(rgb_img)
    model_status = get_cv_model_status(models_dir=models_dir)

    return {
        "experimental_status": model_status["experimental_status"],
        "trained_model_available": model_status["trained_model_available"],
        "predicted_class": None,
        "confidence": None,
        "model_architecture": model_status["model_architecture"],
        "dataset_status": model_status["dataset_status"],
        "quality_report": {
            "image_format": quality.image_format,
            "width": quality.width,
            "height": quality.height,
            "file_size_bytes": quality.file_size_bytes,
            "mean_luminance": quality.mean_luminance,
            "lighting_assessment": quality.lighting_assessment,
            "warnings": quality.warnings,
        },
        "sclera_roi_report": {
            "roi_candidate_fraction": roi.roi_candidate_fraction,
            "mean_rgb": list(roi.mean_rgb),
            "yellow_to_blue_ratio_proxy": roi.yellow_to_blue_ratio_proxy,
            "roi_note": roi.roi_note,
        },
        "disclaimer": (
            "Experimental sclera computer vision research tool only. Does NOT diagnose jaundice, "
            "measure serum bilirubin levels, or replace laboratory testing and clinical examination."
        ),
    }
