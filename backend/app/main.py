"""Unified modular FastAPI application factory for Jaundice AI."""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.app.api.admin import router as admin_router
from backend.app.api.analytics import router as analytics_router
from backend.app.api.assistant import router as assistant_router
from backend.app.api.auth import router as auth_router
from backend.app.api.compatibility import router as compatibility_router
from backend.app.api.explainability import router as explainability_router
from backend.app.api.eye_analysis import router as eye_router
from backend.app.api.health import router as health_router
from backend.app.api.patients import router as patients_router
from backend.app.api.prediction import router as prediction_router
from backend.app.api.reports import router as reports_router
from backend.app.core.config import AppSettings, parse_allowed_origins
from backend.app.database.session import get_session_factory, init_db, seed_model_versions


@asynccontextmanager
async def _lifespan(_app: FastAPI):
    from backend.app.services.model_loader import get_model_registry

    registry = get_model_registry()
    init_db()
    factory = get_session_factory()
    with factory() as db:
        seed_model_versions(db, active_model_key=registry.selected_model_key)
    yield


def create_app() -> FastAPI:
    """Build and configure the unified Jaundice AI FastAPI service."""
    settings = AppSettings()
    application = FastAPI(
        title=settings.app_name,
        description=(
            "Experimental ILPD Liver Disease Classification, SHAP Explainability, "
            "Authentication & Audit Persistence, and Global WHO Mortality Analytics API"
        ),
        version=settings.app_version,
        lifespan=_lifespan,
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=parse_allowed_origins(),
        allow_credentials=False,
        allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
        allow_headers=["Content-Type", "Accept", "Authorization"],
    )

    application.include_router(health_router)
    application.include_router(compatibility_router)
    application.include_router(auth_router)
    application.include_router(patients_router)
    application.include_router(prediction_router)
    application.include_router(explainability_router)
    application.include_router(analytics_router)
    application.include_router(reports_router)
    application.include_router(eye_router)
    application.include_router(assistant_router)
    application.include_router(admin_router)

    @application.get("/")
    def root() -> dict[str, str]:
        return {
            "project": "Jaundice AI",
            "message": "Welcome to Jaundice AI Unified API",
            "status": "Running successfully",
            "version": settings.app_version,
        }

    return application


app = create_app()
