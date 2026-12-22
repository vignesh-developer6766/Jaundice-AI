"""Core backend configuration, CORS origins, database URL, and JWT security settings."""

from dataclasses import dataclass
import os
from pathlib import Path
import secrets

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

# Ephemeral process-local secret fallback so local dev never embeds a static known string.
_DEV_EPHEMERAL_JWT_SECRET = secrets.token_urlsafe(48)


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


def resolve_database_url() -> str:
    """Resolve DATABASE_URL with Render postgres:// normalization and local SQLite fallback."""
    raw = os.getenv("DATABASE_URL", "").strip()
    if not raw:
        return f"sqlite:///{(ROOT_DIR / 'jaundice_ai_dev.db').as_posix()}"
    if raw.startswith("postgres://"):
        return "postgresql://" + raw[len("postgres://") :]
    return raw


def resolve_jwt_secret() -> str:
    """Return configured JWT_SECRET_KEY or an ephemeral development secret."""
    configured = os.getenv("JWT_SECRET_KEY", "").strip()
    if len(configured) >= 16:
        return configured
    return _DEV_EPHEMERAL_JWT_SECRET


@dataclass(frozen=True)
class AppSettings:
    """Immutable application settings for the Jaundice AI backend."""

    app_name: str = "Jaundice AI API"
    app_version: str = "2.0.0"
    baseline_model_path: Path = MODELS_DIR / "liver_disease_pipeline.pkl"
    ml_models_dir: Path = ML_ARTIFACTS_DIR / "models"
    public_health_processed_dir: Path = DATA_DIR / "public_health" / "processed"
    database_url: str = ""
    jwt_secret_key: str = ""
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60

    def __post_init__(self) -> None:
        if not self.database_url:
            object.__setattr__(self, "database_url", resolve_database_url())
        if not self.jwt_secret_key:
            object.__setattr__(self, "jwt_secret_key", resolve_jwt_secret())
