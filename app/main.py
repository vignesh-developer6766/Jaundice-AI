from pathlib import Path

import joblib
import pandas as pd

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field


# ==========================================
# 1. INITIALIZE FASTAPI APPLICATION
# ==========================================

app = FastAPI(
    title="Jaundice AI API",
    description="Experimental ILPD Liver Disease Classification API",
    version="1.0.0"
)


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
    print("ML Model loaded successfully!")

except Exception as error:
    model = None
    print(f"Model loading failed: {error}")


# ==========================================
# 3. PATIENT INPUT VALIDATION
# ==========================================

class PatientData(BaseModel):

    age: int = Field(..., gt=0, le=120)

    gender: str

    total_bilirubin: float = Field(..., ge=0)

    direct_bilirubin: float = Field(..., ge=0)

    alkaline_phosphotase: float = Field(..., ge=0)

    sgpt: float = Field(..., ge=0)

    sgot: float = Field(..., ge=0)

    total_proteins: float = Field(..., ge=0)

    albumin: float = Field(..., ge=0)

    ag_ratio: float = Field(..., ge=0)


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
        "status": "Healthy",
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

    except Exception as error:

        raise HTTPException(
            status_code=500,
            detail=f"Prediction failed: {str(error)}"
        )