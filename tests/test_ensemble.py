"""Automated Phase 6 Hybrid Soft-Voting Ensemble verification tests."""

import json

import joblib
import numpy as np

from ml.src.ensemble import compute_cv_roc_auc_weights
from ml.src.preprocessing import (
    FEATURE_COLUMNS,
    RAW_ILPD_PATH,
    deduplicate_ilpd,
    load_raw_ilpd,
    split_ilpd_train_test,
)
from ml.src.train_models import ARTIFACTS_METRICS_DIR, ARTIFACTS_MODELS_DIR


def test_ensemble_weights_reproduce_cv_roc_auc_proportions():
    info = compute_cv_roc_auc_weights()
    weights = info["exact_weights"]
    assert np.isclose(sum(weights.values()), 1.0, atol=1e-3)
    expected = {
        key: round(score / sum(info["cv_roc_auc_scores"].values()), 4)
        for key, score in info["cv_roc_auc_scores"].items()
    }
    assert weights == expected


def test_hybrid_ensemble_artifacts_exist_and_predict_validly():
    model_path = ARTIFACTS_MODELS_DIR / "hybrid_ensemble_pipeline.pkl"
    metrics_path = ARTIFACTS_METRICS_DIR / "hybrid_ensemble_cv.json"
    assert model_path.is_file()
    assert metrics_path.is_file()

    report = json.loads(metrics_path.read_text(encoding="utf-8"))
    assert report["model_key"] == "hybrid_ensemble"
    assert report["train_rows"] == 456
    assert report["cv_folds"] == 5
    assert report["repeated_cv"]["n_repeats"] == 3
    assert report["repeated_cv"]["fold_count"] == 15
    assert 0.0 <= report["thresholds"]["decision"] <= 1.0
    assert report["thresholds"]["probability_bands"]["low_moderate"] < report["thresholds"]["probability_bands"]["moderate_high"]

    pipe = joblib.load(model_path)
    assert list(pipe.feature_names_in_) == FEATURE_COLUMNS
    assert list(pipe.classes_) == [0, 1]

    dedup_df, _ = deduplicate_ilpd(load_raw_ilpd(RAW_ILPD_PATH))
    _, X_test, _, _ = split_ilpd_train_test(dedup_df)

    probs = pipe.predict_proba(X_test)
    assert probs.shape == (114, 2)
    assert np.allclose(probs.sum(axis=1), 1.0)

    # Verify soft-voting probability equals weighted average of its 3 component estimators
    X_t = pipe.named_steps["preprocessor"].transform(X_test)
    voting = pipe.named_steps["classifier"]
    w = np.asarray(voting.weights, dtype=float)
    w = w / w.sum()
    expected_probs = sum(
        weight * est.predict_proba(X_t)
        for weight, est in zip(w, voting.estimators_)
    )
    assert np.allclose(probs, expected_probs, atol=1e-6)

    # Verify missing A/G Ratio works cleanly
    sample_nan = X_test.iloc[[0]].copy()
    sample_nan.iloc[0, sample_nan.columns.get_loc("A/G Ratio")] = np.nan
    nan_prob = pipe.predict_proba(sample_nan)
    assert nan_prob.shape == (1, 2)
    assert np.allclose(nan_prob.sum(axis=1), 1.0)
