"""Verification tests for the stacking comparison artifact."""

import json

import joblib

from ml.src.preprocessing import (
    FEATURE_COLUMNS,
    RAW_ILPD_PATH,
    deduplicate_ilpd,
    load_raw_ilpd,
    split_ilpd_train_test,
)
from ml.src.train_models import ARTIFACTS_METRICS_DIR, ARTIFACTS_MODELS_DIR


def test_stacking_artifacts_report_fold_contained_smote_and_predict():
    model_path = ARTIFACTS_MODELS_DIR / "stacking_pipeline.pkl"
    metrics_path = ARTIFACTS_METRICS_DIR / "stacking_cv.json"
    assert model_path.is_file()
    assert metrics_path.is_file()

    report = json.loads(metrics_path.read_text(encoding="utf-8"))
    assert report["model_key"] == "stacking"
    assert report["train_rows"] == 456
    assert report["repeated_cv"]["fold_count"] == 15
    assert report["use_smote_in_base_estimator_folds"] is True
    assert report["thresholds"]["decision_selection"].startswith("Maximum balanced accuracy")

    model = joblib.load(model_path)
    assert list(model.feature_names_in_) == FEATURE_COLUMNS
    assert list(model.classes_) == [0, 1]

    clean_df, _ = deduplicate_ilpd(load_raw_ilpd(RAW_ILPD_PATH))
    _, X_test, _, _ = split_ilpd_train_test(clean_df)
    assert model.predict_proba(X_test).shape == (114, 2)
