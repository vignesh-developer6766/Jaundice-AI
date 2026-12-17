"""Core backend configuration and settings."""

from dataclasses import dataclass
import os
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent.parent.parent
MODELS_DIR = ROOT_DIR / "models"
ML_ARTIFACTS_DIR = ROOT_DIR / "ml" / "artifacts"
DATA_DIR = ROOT_DIR / "data"

DEFAULT_ALLOWED_ORIGINS = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:4173",
    "http://127.0.0.1:4173",
]


def parse_allowed_origins() -> list[str]:
    """Read comma-separated CORS origins from ALLOWED_ORIGINS, excluding wildcards."""
    raw = os.getenv("ALLOWED_ORIGINS", "").strip()
    if not raw:
        return DEFAULT_ALLOWED_ORIGINS
    origins = [
        origin.strip().rstrip("/")
        for origin in raw.split(",")
        if origin.strip() and origin.strip() != "*"
    ]
    return origins or DEFAULT_ALLOWED_ORIGINS


@dataclass(frozen=True)
class AppSettings:
    """Immutable application settings for the Jaundice AI backend."""

    app_name: str = "Jaundice AI API"
    app_version: str = "1.0.0"
    baseline_model_path: Path = MODELS_DIR / "liver_disease_pipeline.pkl"
    ml_models_dir: Path = ML_ARTIFACTS_DIR / "models"
    public_health_processed_dir: Path = DATA_DIR / "public_health" / "processed"
