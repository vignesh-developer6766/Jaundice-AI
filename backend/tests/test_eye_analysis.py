"""Automated Phase 17.4 Computer Vision tests for Experimental Eye/Sclera Analysis."""

from __future__ import annotations

import io

from fastapi.testclient import TestClient
from PIL import Image, ImageDraw

from app.main import app as root_app


def _make_synthetic_eye_png(
    size: tuple[int, int] = (256, 192),
    sclera_rgb: tuple[int, int, int] = (225, 225, 225),
    bg_rgb: tuple[int, int, int] = (180, 150, 130),
    iris_rgb: tuple[int, int, int] = (40, 30, 20),
) -> bytes:
    """Create a synthetic ocular-like test image with bright sclera & dark central iris."""
    img = Image.new("RGB", size, bg_rgb)
    draw = ImageDraw.Draw(img)
    w, h = size
    # Horizontal eye sclera ellipse
    draw.ellipse([w * 0.15, h * 0.25, w * 0.85, h * 0.75], fill=sclera_rgb)
    # Dark central iris/pupil
    draw.ellipse([w * 0.42, h * 0.35, w * 0.58, h * 0.65], fill=iris_rgb)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def test_eye_analysis_status_reports_honest_untrained_state():
    client = TestClient(root_app)
    res = client.get("/api/v1/eye-analysis/status")
    assert res.status_code == 200
    body = res.json()
    assert body["trained_model_available"] is False
    assert body["experimental_status"] == "experimental_model_not_trained"


def test_valid_eye_image_returns_quality_and_sclera_roi_without_fake_diagnosis():
    client = TestClient(root_app)
    png_bytes = _make_synthetic_eye_png()
    res = client.post(
        "/api/v1/eye-analysis",
        files={"file": ("synthetic_eye.png", png_bytes, "image/png")},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["trained_model_available"] is False
    assert body["predicted_class"] is None
    assert body["confidence"] is None
    assert body["quality_report"]["image_format"] == "PNG"
    assert body["quality_report"]["width"] == 256
    assert body["sclera_roi_report"]["roi_candidate_fraction"] > 0.1
    assert "does not diagnose jaundice" in body["disclaimer"].lower()


def test_lighting_extremes_produce_explicit_quality_warnings():
    client = TestClient(root_app)

    dark_img = _make_synthetic_eye_png(sclera_rgb=(20, 20, 20), bg_rgb=(15, 15, 15))
    res_dark = client.post(
        "/api/v1/eye-analysis",
        files={"file": ("dark_eye.png", dark_img, "image/png")},
    )
    assert res_dark.status_code == 200
    assert "underexposed" in res_dark.json()["quality_report"]["lighting_assessment"].lower()

    glare_img = _make_synthetic_eye_png(sclera_rgb=(252, 252, 252), bg_rgb=(250, 250, 250), iris_rgb=(245, 245, 245))
    res_glare = client.post(
        "/api/v1/eye-analysis",
        files={"file": ("glare_eye.png", glare_img, "image/png")},
    )
    assert res_glare.status_code == 200
    assert "overexposed" in res_glare.json()["quality_report"]["lighting_assessment"].lower()


def test_corrupted_unsupported_and_low_resolution_images_rejected_with_422():
    client = TestClient(root_app)

    # Corrupted bytes
    assert (
        client.post(
            "/api/v1/eye-analysis",
            files={"file": ("corrupt.jpg", b"not-a-valid-jpeg-stream", "image/jpeg")},
        ).status_code
        == 422
    )

    # Empty upload
    assert (
        client.post(
            "/api/v1/eye-analysis",
            files={"file": ("empty.png", b"", "image/png")},
        ).status_code
        == 422
    )

    # Unsupported GIF format
    gif_buf = io.BytesIO()
    Image.new("RGB", (200, 200), (200, 200, 200)).save(gif_buf, format="GIF")
    res_gif = client.post(
        "/api/v1/eye-analysis",
        files={"file": ("anim.gif", gif_buf.getvalue(), "image/gif")},
    )
    assert res_gif.status_code == 422
    assert "unsupported image format" in res_gif.json()["detail"].lower()

    # Low resolution 64x64
    small_png = _make_synthetic_eye_png(size=(64, 64))
    res_small = client.post(
        "/api/v1/eye-analysis",
        files={"file": ("tiny.png", small_png, "image/png")},
    )
    assert res_small.status_code == 422
    assert "below minimum" in res_small.json()["detail"].lower()
