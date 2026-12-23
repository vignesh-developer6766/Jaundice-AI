"""Primary FastAPI entrypoint with blueprint-compatible routes and versioned APIs."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.app.api.admin import router as admin_router
from backend.app.api.analytics import router as analytics_router
from backend.app.api.assistant import router as assistant_router
from backend.app.api.auth import router as auth_router
from backend.app.api.compatibility import router as compatibility_router
from backend.app.api.explainability import router as explainability_router
from backend.app.api.eye_analysis import router as eye_router
from backend.app.api.health import router as v1_health_router
from backend.app.api.patients import router as patients_router
from backend.app.api.prediction import router as prediction_router
from backend.app.api.reports import router as reports_router
from backend.app.core.config import AppSettings, parse_allowed_origins
from backend.app.main import _lifespan as backend_lifespan

settings = AppSettings()
app = FastAPI(
    title=settings.app_name,
    description=(
        "Explainable ILPD liver-disease screening and source-attributed "
        "population-level mortality analytics API"
    ),
    version=settings.app_version,
    lifespan=backend_lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=parse_allowed_origins(),
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "Accept", "Authorization"],
)

app.include_router(compatibility_router)
app.include_router(v1_health_router)
app.include_router(auth_router)
app.include_router(patients_router)
app.include_router(prediction_router)
app.include_router(explainability_router)
app.include_router(analytics_router)
app.include_router(reports_router)
app.include_router(eye_router)
app.include_router(assistant_router)
app.include_router(admin_router)


@app.get("/")
def home() -> dict[str, str]:
    return {
        "project": "Jaundice AI",
        "message": "Welcome to Jaundice AI API",
        "status": "Running successfully",
        "version": settings.app_version,
    }
