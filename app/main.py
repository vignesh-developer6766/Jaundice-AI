import logging
import os
from pathlib import Path

import joblib
import pandas as pd

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from backend.app.api.admin import router as admin_router
from backend.app.api.analytics import router as analytics_router
from backend.app.api.assistant import router as assistant_router
from backend.app.api.auth import router as auth_router
from backend.app.api.explainability import router as explainability_router
from backend.app.api.eye_analysis import router as eye_router
from backend.app.api.health import router as v1_health_router
from backend.app.api.patients import router as patients_router
from backend.app.api.prediction import router as prediction_router
from backend.app.api.reports import router as reports_router
from backend.app.main import _lifespan as backend_lifespan

logger = logging.getLogger("jaundice_ai")

DEFAULT_ALLOWED_ORIGINS = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:4173",
    "http://127.0.0.1:4173",
]


def get_allowed_origins() -> list[str]:
    """Read comma-separated CORS origins from ALLOWED_ORIGINS, or default to local Vite dev origins."""
    raw = os.getenv("ALLOWED_ORIGINS", "").strip()
    if not raw:
        return DEFAULT_ALLOWED_ORIGINS
    origins = [
        origin.strip().rstrip("/")
        for origin in raw.split(",")
        if origin.strip() and origin.strip() != "*"
    ]
    return origins or DEFAULT_ALLOWED_ORIGINS


# ==========================================
# 1. INITIALIZE FASTAPI APPLICATION
# ==========================================

app = FastAPI(
    title="Jaundice AI API",
    description="Experimental ILPD Liver Disease Classification API",
    version="1.0.0",
    lifespan=backend_lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=get_allowed_origins(),
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "Accept", "Authorization"],
)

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


# ==========================================
# 2. LOAD TRAINED MACHINE LEARNING MODEL
# ==========================================

MODEL_PATH = (
    Path(__file__).resolve().parent.parent
    / "models"
    / "liver_disease_pipeline.pkl"
)

try:
    model = joblib.load(MODEL_PATH)
    logger.info("ML Model loaded successfully.")

except Exception:
    model = None
    logger.exception("ML model loading failed.")


# ==========================================
# 3. PATIENT INPUT VALIDATION
# ==========================================

class PatientData(BaseModel):

    age: int = Field(..., gt=0, le=120)

    gender: str

    total_bilirubin: float = Field(..., ge=0, allow_inf_nan=False)

    direct_bilirubin: float = Field(..., ge=0, allow_inf_nan=False)

    alkaline_phosphotase: float = Field(..., ge=0, allow_inf_nan=False)

    sgpt: float = Field(..., ge=0, allow_inf_nan=False)

    sgot: float = Field(..., ge=0, allow_inf_nan=False)

    total_proteins: float = Field(..., ge=0, allow_inf_nan=False)

    albumin: float = Field(..., ge=0, allow_inf_nan=False)

    ag_ratio: float = Field(..., ge=0, allow_inf_nan=False)


# ==========================================
# 4. HOME API
# ==========================================

@app.get("/")
def home():

    return {
        "project": "Jaundice AI",
        "message": "Welcome to Jaundice AI API",
        "status": "Running successfully",
        "version": "1.0.0"
    }


# ==========================================
# 5. HEALTH CHECK API
# ==========================================

@app.get("/health")
def health_check():

    return {
        "status": "Healthy" if model is not None else "Degraded",
        "application": "Jaundice AI",
        "model_loaded": model is not None
    }


# ==========================================
# 6. MACHINE LEARNING PREDICTION API
# ==========================================

@app.post("/predict")
def predict(data: PatientData):

    # Check whether model is available
    if model is None:

        raise HTTPException(
            status_code=503,
            detail="ML model is not available."
        )

    # Validate gender
    gender = data.gender.strip().title()

    if gender not in ["Male", "Female"]:

        raise HTTPException(
            status_code=400,
            detail="Gender must be Male or Female."
        )

    # Convert patient information into DataFrame
    patient_df = pd.DataFrame([{

        "Age": data.age,

        "Gender": gender,

        "TB": data.total_bilirubin,

        "DB": data.direct_bilirubin,

        "Alkphos": data.alkaline_phosphotase,

        "Sgpt": data.sgpt,

        "Sgot": data.sgot,

        "TP": data.total_proteins,

        "ALB": data.albumin,

        "A/G Ratio": data.ag_ratio

    }])

    try:

        # Generate ML prediction
        prediction = int(model.predict(patient_df)[0])

        # Interpret model output
        if prediction == 1:

            result = "Liver Disease Class (Selector 1)"

        elif prediction == 2:

            result = "Non-Liver-Disease Class (Selector 2)"

        else:

            raise ValueError("Unexpected model prediction.")

        return {

            "project": "Jaundice AI",

            "prediction": prediction,

            "result": result,

            "message": (
                "Experimental ILPD liver-disease classification. "
                "This is not a medical diagnosis."
            )

        }

    except Exception:
        logger.exception("Prediction failed during inference.")
        raise HTTPException(
            status_code=500,
            detail="An internal error occurred while generating the prediction."
        )