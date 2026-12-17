"""Automated Phase 8 SHAP explainability verification tests."""

import json

import joblib
import numpy as np
import pandas as pd

from ml.src.evaluate import ARTIFACTS_PLOTS_DIR
from ml.src.explain import (
    HYBRID_MODEL_PATH,
    SHAP_BACKGROUND_PATH,
    SHAP_GLOBAL_PATH,
    explain_single_patient,
)
from ml.src.preprocessing import FEATURE_COLUMNS


def test_global_shap_artifacts_exist_and_verify_additivity():
    assert SHAP_BACKGROUND_PATH.is_file()
    assert SHAP_GLOBAL_PATH.is_file()
    assert (ARTIFACTS_PLOTS_DIR / "shap_summary.png").is_file()
    assert (ARTIFACTS_PLOTS_DIR / "shap_bar.png").is_file()

    summary = json.loads(SHAP_GLOBAL_PATH.read_text(encoding="utf-8"))
    assert summary["background_samples"] == 50
    assert summary["evaluated_samples"] == 114
    assert summary["max_additivity_error"] < 1e-6

    ranked = summary["global_feature_importance"]
    assert len(ranked) == 10
    assert {item["feature"] for item in ranked} == set(FEATURE_COLUMNS)
    assert [item["rank"] for item in ranked] == list(range(1, 11))


def test_individual_shap_explanation_matches_pipeline_probability_and_is_reproducible():
    pipe = joblib.load(HYBRID_MODEL_PATH)
    bg = np.load(SHAP_BACKGROUND_PATH)

    patient_df = pd.DataFrame(
        [
            {
                "Age": 52,
                "Gender": "Male",
                "TB": 3.4,
                "DB": 1.6,
                "Alkphos": 280.0,
                "Sgpt": 78.0,
                "Sgot": 92.0,
                "TP": 6.2,
                "ALB": 2.9,
                "A/G Ratio": 0.88,
            }
        ]
    )

    exp1 = explain_single_patient(patient_df, pipeline=pipe, background_transformed=bg)
    exp2 = explain_single_patient(patient_df, pipeline=pipe, background_transformed=bg)

    assert exp1["target_class_explained"] == 1
    assert exp1["predicted_selector"] in (1, 2)
    assert exp1["additivity_error"] < 1e-6

    expected_prob = float(pipe.predict_proba(patient_df[FEATURE_COLUMNS])[0, 1])
    assert abs(exp1["predicted_class_1_probability"] - expected_prob) < 1e-5

    # Sum of 10 aggregated feature contributions + base_value matches predicted prob
    total_contrib = sum(c["shap_value"] for c in exp1["feature_contributions"])
    assert abs((exp1["base_value"] + total_contrib) - exp1["predicted_class_1_probability"]) < 1e-4

    # Reproducibility check
    assert exp1["feature_contributions"] == exp2["feature_contributions"]
    assert all(c["shap_value"] > 0 for c in exp1["positive_contributions"])
    assert all(c["shap_value"] < 0 for c in exp1["negative_contributions"])
