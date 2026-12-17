"""Modular model training and 5-fold stratified CV tuning for Jaundice AI.

All hyperparameter tuning and model selection execute strictly on the 80% training
split using StratifiedKFold cross-validation inside an imbalanced-learn Pipeline
(preprocessing + training-fold SMOTE + estimator), keeping the 20% test set untouched.
"""

import argparse
import json
from pathlib import Path
import time
from typing import Any

import joblib
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GridSearchCV, StratifiedKFold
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

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
ARTIFACTS_MODELS_DIR = ROOT_DIR / "ml" / "artifacts" / "models"
ARTIFACTS_METRICS_DIR = ROOT_DIR / "ml" / "artifacts" / "metrics"


def get_model_specs(random_state: int = RANDOM_STATE) -> dict[str, dict[str, Any]]:
    """Return supported estimator specs and hyperparameter search grids."""
    return {
        "logistic_regression": {
            "display_name": "Logistic Regression",
            "estimator": LogisticRegression(max_iter=2000, random_state=random_state),
            "param_grid": {
                "classifier__C": [0.01, 0.1, 0.5, 1.0, 5.0, 10.0],
                "classifier__solver": ["lbfgs"],
            },
            "use_smote": True,
        },
        "random_forest": {
            "display_name": "Random Forest",
            "estimator": RandomForestClassifier(random_state=random_state, n_jobs=-1),
            "param_grid": {
                "classifier__n_estimators": [100, 200],
                "classifier__max_depth": [None, 6, 10],
                "classifier__min_samples_split": [2, 5, 10],
                "classifier__min_samples_leaf": [1, 2, 4],
            },
            "use_smote": True,
        },
        "xgboost": {
            "display_name": "XGBoost",
            "estimator": XGBClassifier(
                eval_metric="logloss",
                random_state=random_state,
                n_jobs=-1,
            ),
            "param_grid": {
                "classifier__n_estimators": [100, 200],
                "classifier__max_depth": [3, 5],
                "classifier__learning_rate": [0.03, 0.1],
                "classifier__subsample": [0.8, 1.0],
                "classifier__colsample_bytree": [0.8, 1.0],
            },
            "use_smote": True,
        },
    }


def train_and_tune_model(
    model_key: str,
    random_state: int = RANDOM_STATE,
) -> dict[str, Any]:
    """Tune and fit a named model strictly on the ILPD training split."""
    specs = get_model_specs(random_state=random_state)
    if model_key not in specs:
        raise ValueError(f"Unsupported model key: {model_key!r}")

    spec = specs[model_key]
    raw_df = load_raw_ilpd(RAW_ILPD_PATH)
    clean_df, _ = deduplicate_ilpd(raw_df)
    X_train, _, y_train, _ = split_ilpd_train_test(clean_df, random_state=random_state)
    y_train_bin = encode_binary_target(y_train)

    pipeline = build_training_pipeline(
        estimator=spec["estimator"],
        use_smote=spec["use_smote"],
        random_state=random_state,
    )
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=random_state)
    scoring = {
        "roc_auc": "roc_auc",
        "accuracy": "accuracy",
        "precision": "precision",
        "recall": "recall",
        "f1": "f1",
    }

    search = GridSearchCV(
        estimator=pipeline,
        param_grid=spec["param_grid"],
        cv=cv,
        scoring=scoring,
        refit="roc_auc",
        n_jobs=-1,
        return_train_score=False,
    )

    start_time = time.perf_counter()
    search.fit(X_train, y_train_bin)
    elapsed_seconds = round(time.perf_counter() - start_time, 4)

    best_idx = int(search.best_index_)
    cv_results = search.cv_results_
    cv_summary = {
        metric: {
            "mean": round(float(cv_results[f"mean_test_{metric}"][best_idx]), 4),
            "std": round(float(cv_results[f"std_test_{metric}"][best_idx]), 4),
        }
        for metric in scoring
    }

    ARTIFACTS_MODELS_DIR.mkdir(parents=True, exist_ok=True)
    ARTIFACTS_METRICS_DIR.mkdir(parents=True, exist_ok=True)

    model_path = ARTIFACTS_MODELS_DIR / f"{model_key}_pipeline.pkl"
    metrics_path = ARTIFACTS_METRICS_DIR / f"{model_key}_cv.json"

    joblib.dump(search.best_estimator_, model_path)

    report = {
        "model_key": model_key,
        "display_name": spec["display_name"],
        "train_rows": int(len(X_train)),
        "cv_folds": 5,
        "use_smote_in_folds": bool(spec["use_smote"]),
        "random_state": random_state,
        "best_params": search.best_params_,
        "training_seconds": elapsed_seconds,
        "cv_metrics": cv_summary,
        "artifact_path": str(model_path.relative_to(ROOT_DIR)).replace("\\", "/"),
    }

    metrics_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description="Train Jaundice AI models via 5-fold CV.")
    parser.add_argument(
        "--model",
        required=True,
        choices=list(get_model_specs().keys()),
        help="Model key to train and tune.",
    )
    args = parser.parse_args()
    result = train_and_tune_model(args.model)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
