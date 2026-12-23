"""SQLAlchemy engine, DeclarativeBase, session dependency, and bootstrap seeding."""

from __future__ import annotations

from collections.abc import Generator
from functools import lru_cache
import json
from pathlib import Path

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from backend.app.core.config import AppSettings, ML_ARTIFACTS_DIR


class Base(DeclarativeBase):
    """Shared declarative base for all Jaundice AI ORM entities."""


def create_engine_for_url(database_url: str) -> Engine:
    """Create a SQLAlchemy Engine tuned for either PostgreSQL or SQLite."""
    connect_args = (
        {"check_same_thread": False} if database_url.startswith("sqlite") else {}
    )
    return create_engine(
        database_url,
        connect_args=connect_args,
        pool_pre_ping=True,
        future=True,
    )


@lru_cache(maxsize=4)
def _cached_session_factory(database_url: str) -> sessionmaker[Session]:
    engine = create_engine_for_url(database_url)
    return sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)


def get_session_factory(database_url: str | None = None) -> sessionmaker[Session]:
    """Return cached sessionmaker bound to resolved DATABASE_URL or provided override."""
    url = database_url or AppSettings().database_url
    return _cached_session_factory(url)


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency yielding a scoped SQLAlchemy Session."""
    factory = get_session_factory()
    db = factory()
    try:
        yield db
    finally:
        db.close()


def init_db(database_url: str | None = None) -> None:
    """Create missing tables safely (used for local bootstrap alongside Alembic)."""
    import backend.app.models.entities  # noqa: F401

    url = database_url or AppSettings().database_url
    engine = create_engine_for_url(url)
    Base.metadata.create_all(bind=engine)


def seed_model_versions(
    db: Session,
    metadata_path: Path | None = None,
    *,
    active_model_key: str | None = None,
) -> int:
    """Idempotently populate ModelVersion registry rows from Phase 7 model_metadata.json."""
    from backend.app.models.entities import ModelVersion

    meta_file = metadata_path or (ML_ARTIFACTS_DIR / "metadata" / "model_metadata.json")
    if not meta_file.is_file():
        return 0

    meta = json.loads(meta_file.read_text(encoding="utf-8"))
    if active_model_key is None:
        selected_file = meta_file.parent / "selected_model.json"
        selected_metadata = (
            json.loads(selected_file.read_text(encoding="utf-8"))
            if selected_file.is_file()
            else meta.get("selected_model", {})
        )
        active_model_key = str(
            selected_metadata.get("model_key", "hybrid_ensemble")
        )
    version = str(meta.get("model_version", "2.0.0-hybrid-research"))
    dataset = str(meta.get("dataset", "Indian Liver Patient Dataset (UCI ID: 225)"))

    inserted = 0
    changed = False
    for row in meta.get("test_comparison", []):
        model_key = str(row["model_key"])
        existing = db.query(ModelVersion).filter(ModelVersion.model_key == model_key).first()
        if existing is not None:
            is_active = model_key == active_model_key
            if existing.is_active != is_active:
                existing.is_active = is_active
                changed = True
            continue
        db.add(
            ModelVersion(
                model_key=model_key,
                model_name=str(row["model_name"]),
                version=version,
                dataset_version=dataset,
                artifact_path=f"ml/artifacts/models/{model_key}_pipeline.pkl",
                metrics_json=json.dumps(row),
                is_active=(model_key == active_model_key),
            )
        )
        inserted += 1

    if inserted > 0 or changed:
        db.commit()
    return inserted


def check_db_connectivity(db: Session) -> bool:
    """Execute lightweight SELECT 1 health probe."""
    try:
        db.execute(text("SELECT 1"))
        return True
    except Exception:
        return False
