"""Automated Phase 4 Random Forest training & artifact verification tests."""

import json

import joblib
import numpy as np

from ml.src.preprocessing import (
    FEATURE_COLUMNS,
    RAW_ILPD_PATH,
    deduplicate_ilpd,
    load_raw_ilpd,
    split_ilpd_train_test,
)
from ml.src.train_models import ARTIFACTS_METRICS_DIR, ARTIFACTS_MODELS_DIR


def test_random_forest_artifacts_exist_and_metadata_valid():
    model_path = ARTIFACTS_MODELS_DIR / "random_forest_pipeline.pkl"
    metrics_path = ARTIFACTS_METRICS_DIR / "random_forest_cv.json"

    assert model_path.is_file()
    assert metrics_path.is_file()

    report = json.loads(metrics_path.read_text(encoding="utf-8"))
    assert report["model_key"] == "random_forest"
    assert report["train_rows"] == 456
    assert report["cv_folds"] == 5
    assert report["use_smote_in_folds"] is True
    assert 0.0 <= report["cv_metrics"]["roc_auc"]["mean"] <= 1.0


def test_random_forest_pipeline_reloads_predicts_and_exposes_importances():
    model_path = ARTIFACTS_MODELS_DIR / "random_forest_pipeline.pkl"
    pipe = joblib.load(model_path)

    assert list(pipe.feature_names_in_) == FEATURE_COLUMNS
    assert list(pipe.classes_) == [0, 1]

    importances = pipe.named_steps["classifier"].feature_importances_
    assert len(importances) == 11
    assert np.isclose(importances.sum(), 1.0)

    dedup_df, _ = deduplicate_ilpd(load_raw_ilpd(RAW_ILPD_PATH))
    _, X_test, _, _ = split_ilpd_train_test(dedup_df)

    preds = pipe.predict(X_test)
    probs = pipe.predict_proba(X_test)
    assert preds.shape == (114,)
    assert probs.shape == (114, 2)
    assert np.allclose(probs.sum(axis=1), 1.0)

    sample_with_nan = X_test.iloc[[0]].copy()
    sample_with_nan.iloc[0, sample_with_nan.columns.get_loc("A/G Ratio")] = np.nan
    nan_prob = pipe.predict_proba(sample_with_nan)
    assert nan_prob.shape == (1, 2)
    assert np.allclose(nan_prob.sum(axis=1), 1.0)
