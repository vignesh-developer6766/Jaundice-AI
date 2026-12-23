"""Stacked generalization comparison using fold-contained component pipelines."""

from __future__ import annotations

import json
from pathlib import Path
import time
from typing import Any

import joblib
from sklearn.ensemble import RandomForestClassifier, StackingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold
from xgboost import XGBClassifier

from ml.src.preprocessing import (
    RANDOM_STATE,
    RAW_ILPD_PATH,
    build_training_pipeline,
    deduplicate_ilpd,
    encode_binary_target,
    load_raw_ilpd,
    split_ilpd_train_test,
)
from ml.src.train_models import ARTIFACTS_METRICS_DIR, ARTIFACTS_MODELS_DIR, ROOT_DIR
from ml.src.validation import (
    BOOTSTRAP_RESAMPLES,
    bootstrap_confidence_intervals,
    calibration_bins,
    probability_metrics,
    repeated_oof_validation,
    select_balanced_accuracy_threshold,
    select_probability_band_cut_points,
)


def _component_parameters(model_key: str) -> dict[str, Any]:
    path = ARTIFACTS_METRICS_DIR / f"{model_key}_cv.json"
    if not path.is_file():
        raise FileNotFoundError(f"Train {model_key} before building the stacking comparison.")
    report = json.loads(path.read_text(encoding="utf-8"))
    params = report.get("best_params", {})
    return {
        key.removeprefix("classifier__"): value
        for key, value in params.items()
        if key.startswith("classifier__")
    }


def build_stacking_classifier(random_state: int = RANDOM_STATE) -> StackingClassifier:
    """Build a logistic meta-learner over leakage-contained tuned base estimators."""
    lr = LogisticRegression(
        max_iter=2000,
        random_state=random_state,
        **_component_parameters("logistic_regression"),
    )
    rf_params = _component_parameters("random_forest")
    rf = RandomForestClassifier(
        random_state=random_state,
        n_jobs=1,
        **rf_params,
    )
    xgb = XGBClassifier(
        eval_metric="logloss",
        random_state=random_state,
        n_jobs=-1,
        **_component_parameters("xgboost"),
    )
    estimators = [
        ("lr", build_training_pipeline(lr, use_smote=True, random_state=random_state)),
        ("rf", build_training_pipeline(rf, use_smote=True, random_state=random_state)),
        ("xgb", build_training_pipeline(xgb, use_smote=True, random_state=random_state)),
    ]
    return StackingClassifier(
        estimators=estimators,
        final_estimator=LogisticRegression(max_iter=2000, random_state=random_state),
        cv=StratifiedKFold(n_splits=5, shuffle=True, random_state=random_state),
        stack_method="predict_proba",
        passthrough=False,
        n_jobs=-1,
    )


def train_and_evaluate_stacking(random_state: int = RANDOM_STATE) -> dict[str, Any]:
    """Repeated-CV evaluate and fit the stacked model on the training partition only."""
    raw_df = load_raw_ilpd(RAW_ILPD_PATH)
    clean_df, _ = deduplicate_ilpd(raw_df)
    X_train, _, y_train, _ = split_ilpd_train_test(clean_df, random_state=random_state)
    y_train_binary = encode_binary_target(y_train).to_numpy()
    model = build_stacking_classifier(random_state)

    started = time.perf_counter()
    repeated_cv = repeated_oof_validation(
        model,
        X_train,
        y_train_binary,
        random_state=random_state,
    )
    oof_probability = repeated_cv["oof_probabilities"]
    decision_threshold = select_balanced_accuracy_threshold(y_train_binary, oof_probability)
    band_cut_points = select_probability_band_cut_points(oof_probability)
    oof_metrics = probability_metrics(y_train_binary, oof_probability, decision_threshold)
    oof_metrics["confidence_intervals_95"] = bootstrap_confidence_intervals(
        y_train_binary,
        oof_probability,
        decision_threshold,
        n_resamples=BOOTSTRAP_RESAMPLES,
        random_state=random_state,
    )
    model.fit(X_train, y_train_binary)
    elapsed_seconds = round(time.perf_counter() - started, 4)

    ARTIFACTS_MODELS_DIR.mkdir(parents=True, exist_ok=True)
    ARTIFACTS_METRICS_DIR.mkdir(parents=True, exist_ok=True)
    model_path = ARTIFACTS_MODELS_DIR / "stacking_pipeline.pkl"
    metrics_path = ARTIFACTS_METRICS_DIR / "stacking_cv.json"
    joblib.dump(model, model_path)

    report = {
        "model_key": "stacking",
        "display_name": "Stacking Classifier (Logistic Regression Meta-learner)",
        "train_rows": int(len(X_train)),
        "cv_folds": repeated_cv["n_splits"],
        "cv_repeats": repeated_cv["n_repeats"],
        "use_smote_in_base_estimator_folds": True,
        "random_state": random_state,
        "architecture": (
            "Logistic Regression, Random Forest, and XGBoost pipelines each perform "
            "preprocessing and SMOTE inside stacking's internal training folds; "
            "a Logistic Regression meta-learner combines out-of-fold probabilities."
        ),
        "training_and_cv_seconds": elapsed_seconds,
        "repeated_cv": {
            "method": "RepeatedStratifiedKFold around fold-contained StackingClassifier",
            "n_splits": repeated_cv["n_splits"],
            "n_repeats": repeated_cv["n_repeats"],
            "fold_count": repeated_cv["fold_count"],
            "metrics_at_default_threshold_0_5": repeated_cv["fold_metrics"],
        },
        "cv_metrics": repeated_cv["fold_metrics"],
        "oof_metrics": oof_metrics,
        "thresholds": {
            "decision": decision_threshold,
            "decision_selection": "Maximum balanced accuracy on repeated out-of-fold training probabilities",
            "probability_bands": band_cut_points,
            "probability_band_selection": (
                "Empirical one-third and two-third quantile boundaries from repeated "
                "out-of-fold training probabilities; experimental, not clinical cutoffs"
            ),
        },
        "calibration_bins": calibration_bins(y_train_binary, oof_probability),
        "artifact_path": str(model_path.relative_to(ROOT_DIR)).replace("\\", "/"),
    }
    metrics_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


if __name__ == "__main__":
    print(json.dumps(train_and_evaluate_stacking(), indent=2))
