"""Hybrid Soft-Voting Ensemble builder and repeated-CV evaluator for Jaundice AI.

Combines Logistic Regression, Random Forest, and XGBoost using weights proportional
to repeated-CV ROC-AUC scores computed strictly on the 80% training split.
"""

import json
from pathlib import Path
import time
from typing import Any

import joblib
from sklearn.ensemble import RandomForestClassifier, VotingClassifier
from sklearn.linear_model import LogisticRegression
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

PAPER_REPORTED_WEIGHTS = {
    "logistic_regression": 0.34,
    "random_forest": 0.33,
    "xgboost": 0.33,
}


def strip_classifier_prefix(params: dict[str, Any]) -> dict[str, Any]:
    """Strip 'classifier__' GridSearchCV prefix for direct estimator construction."""
    prefix = "classifier__"
    return {
        k[len(prefix) :] if k.startswith(prefix) else k: v for k, v in params.items()
    }


def compute_cv_roc_auc_weights(
    metrics_dir: Path = ARTIFACTS_METRICS_DIR,
) -> dict[str, Any]:
    """Calculate normalized weights proportional to each model's CV ROC-AUC."""
    model_keys = ("logistic_regression", "random_forest", "xgboost")
    aucs: dict[str, float] = {}
    best_params: dict[str, dict[str, Any]] = {}

    for key in model_keys:
        report_path = metrics_dir / f"{key}_cv.json"
        if not report_path.is_file():
            raise FileNotFoundError(
                f"Missing CV report {report_path}. Train {key} before building ensemble."
            )
        report = json.loads(report_path.read_text(encoding="utf-8"))
        aucs[key] = float(report["cv_metrics"]["roc_auc"]["mean"])
        best_params[key] = strip_classifier_prefix(report["best_params"])

    total_auc = sum(aucs.values())
    if total_auc <= 0:
        raise ValueError("Sum of CV ROC-AUC scores must be positive.")

    exact_weights = {k: round(aucs[k] / total_auc, 4) for k in model_keys}
    rounded_2dp = {k: round(aucs[k] / total_auc, 2) for k in model_keys}

    return {
        "cv_roc_auc_scores": aucs,
        "exact_weights": exact_weights,
        "rounded_2dp_weights": rounded_2dp,
        "paper_reported_weights": PAPER_REPORTED_WEIGHTS,
        "matches_paper_rounded_2dp": rounded_2dp == PAPER_REPORTED_WEIGHTS,
        "best_params": best_params,
    }


def build_and_train_hybrid_ensemble(
    random_state: int = RANDOM_STATE,
) -> dict[str, Any]:
    """Repeated-CV evaluate and fit the Hybrid Soft-Voting Ensemble on X_train."""
    weight_info = compute_cv_roc_auc_weights()
    params = weight_info["best_params"]
    weights_list = [
        weight_info["exact_weights"]["logistic_regression"],
        weight_info["exact_weights"]["random_forest"],
        weight_info["exact_weights"]["xgboost"],
    ]

    lr_est = LogisticRegression(
        max_iter=2000, random_state=random_state, **params["logistic_regression"]
    )
    rf_est = RandomForestClassifier(
        random_state=random_state, n_jobs=-1, **params["random_forest"]
    )
    xgb_est = XGBClassifier(
        eval_metric="logloss",
        random_state=random_state,
        n_jobs=-1,
        **params["xgboost"],
    )

    voting_clf = VotingClassifier(
        estimators=[("lr", lr_est), ("rf", rf_est), ("xgb", xgb_est)],
        voting="soft",
        weights=weights_list,
    )

    ensemble_pipeline = build_training_pipeline(
        estimator=voting_clf,
        use_smote=True,
        random_state=random_state,
    )

    raw_df = load_raw_ilpd(RAW_ILPD_PATH)
    clean_df, _ = deduplicate_ilpd(raw_df)
    X_train, _, y_train, _ = split_ilpd_train_test(clean_df, random_state=random_state)
    y_train_bin = encode_binary_target(y_train)

    t0 = time.perf_counter()
    repeated_cv = repeated_oof_validation(
        ensemble_pipeline,
        X_train,
        y_train_bin.to_numpy(),
        random_state=random_state,
    )
    ensemble_pipeline.fit(X_train, y_train_bin)
    elapsed_seconds = round(time.perf_counter() - t0, 4)
    oof_probability = repeated_cv["oof_probabilities"]
    decision_threshold = select_balanced_accuracy_threshold(y_train_bin.to_numpy(), oof_probability)
    band_cut_points = select_probability_band_cut_points(oof_probability)
    oof_metrics = probability_metrics(y_train_bin.to_numpy(), oof_probability, decision_threshold)
    oof_metrics["confidence_intervals_95"] = bootstrap_confidence_intervals(
        y_train_bin.to_numpy(),
        oof_probability,
        decision_threshold,
        n_resamples=BOOTSTRAP_RESAMPLES,
        random_state=random_state,
    )

    ARTIFACTS_MODELS_DIR.mkdir(parents=True, exist_ok=True)
    ARTIFACTS_METRICS_DIR.mkdir(parents=True, exist_ok=True)

    model_path = ARTIFACTS_MODELS_DIR / "hybrid_ensemble_pipeline.pkl"
    metrics_path = ARTIFACTS_METRICS_DIR / "hybrid_ensemble_cv.json"

    joblib.dump(ensemble_pipeline, model_path)

    report = {
        "model_key": "hybrid_ensemble",
        "display_name": "Hybrid Soft-Voting Ensemble (LR + RF + XGBoost)",
        "train_rows": int(len(X_train)),
        "cv_folds": 5,
        "use_smote_in_folds": True,
        "random_state": random_state,
        "weights_method": "Normalized repeated stratified CV mean ROC-AUC proportional weights",
        "weights_used": weight_info["exact_weights"],
        "rounded_2dp_weights": weight_info["rounded_2dp_weights"],
        "paper_reported_weights": weight_info["paper_reported_weights"],
        "matches_paper_rounded_2dp": weight_info["matches_paper_rounded_2dp"],
        "component_cv_roc_auc": weight_info["cv_roc_auc_scores"],
        "training_and_cv_seconds": elapsed_seconds,
        "repeated_cv": {
            "method": "RepeatedStratifiedKFold",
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
        "calibration_bins": calibration_bins(y_train_bin.to_numpy(), oof_probability),
        "artifact_path": str(model_path.relative_to(ROOT_DIR)).replace("\\", "/"),
    }

    metrics_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


if __name__ == "__main__":
    result = build_and_train_hybrid_ensemble()
    print(json.dumps(result, indent=2))
