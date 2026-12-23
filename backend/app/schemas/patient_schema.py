"""Patient input Pydantic schemas and exact 10-feature ILPD column mapping (Phase 11)."""

from __future__ import annotations

from typing import Literal

import pandas as pd
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

ILPD_COLUMN_ORDER = [
    "Age",
    "Gender",
    "TB",
    "DB",
    "Alkphos",
    "Sgpt",
    "Sgot",
    "TP",
    "ALB",
    "A/G Ratio",
]

ModelKey = Literal[
    "hybrid_ensemble",
    "logistic_regression",
    "random_forest",
    "xgboost",
    "stacking",
]


class PatientInput(BaseModel):
    """Validated 10-feature clinical laboratory input matching the ILPD schema."""

    model_config = ConfigDict(str_strip_whitespace=True)

    age: int = Field(..., gt=0, le=120, description="Patient age in years (1-120).")
    gender: str = Field(..., description="Patient sex category: Male or Female.")
    total_bilirubin: float = Field(
        ..., ge=0, le=100, allow_inf_nan=False, description="Total Bilirubin (TB) in mg/dL (0-100)."
    )
    direct_bilirubin: float = Field(
        ..., ge=0, le=100, allow_inf_nan=False, description="Direct Bilirubin (DB) in mg/dL (0-100)."
    )
    alkaline_phosphotase: float = Field(
        ..., ge=0, le=10000, allow_inf_nan=False, description="Alkaline Phosphatase (Alkphos) in IU/L (0-10,000)."
    )
    sgpt: float = Field(..., ge=0, le=10000, allow_inf_nan=False, description="ALT / SGPT in IU/L (0-10,000).")
    sgot: float = Field(..., ge=0, le=10000, allow_inf_nan=False, description="AST / SGOT in IU/L (0-10,000).")
    total_proteins: float = Field(
        ..., ge=0, le=20, allow_inf_nan=False, description="Total Proteins (TP) in g/dL (0-20)."
    )
    albumin: float = Field(..., ge=0, le=10, allow_inf_nan=False, description="Albumin (ALB) in g/dL (0-10).")
    ag_ratio: float = Field(
        ..., ge=0, le=10, allow_inf_nan=False, description="Albumin and Globulin Ratio (A/G Ratio) (0-10)."
    )

    @field_validator("gender")
    @classmethod
    def validate_gender(cls, value: str) -> str:
        normalized = value.strip().title()
        if normalized not in ("Male", "Female"):
            raise ValueError("Gender must be Male or Female.")
        return normalized

    @model_validator(mode="after")
    def direct_bilirubin_does_not_exceed_total(self) -> "PatientInput":
        if self.direct_bilirubin > self.total_bilirubin:
            raise ValueError("Direct bilirubin cannot exceed total bilirubin.")
        return self

    def to_ilpd_dict(self) -> dict[str, int | float | str]:
        """Map validated API fields to the exact 10 ILPD training column names in order."""
        return {
            "Age": self.age,
            "Gender": self.gender,
            "TB": float(self.total_bilirubin),
            "DB": float(self.direct_bilirubin),
            "Alkphos": float(self.alkaline_phosphotase),
            "Sgpt": float(self.sgpt),
            "Sgot": float(self.sgot),
            "TP": float(self.total_proteins),
            "ALB": float(self.albumin),
            "A/G Ratio": float(self.ag_ratio),
        }

    def to_ilpd_dataframe(self) -> pd.DataFrame:
        """Build a 1-row DataFrame preserving the exact 10-column ILPD order."""
        return pd.DataFrame([self.to_ilpd_dict()], columns=ILPD_COLUMN_ORDER)
