"""Held-out evaluation, repeated-CV model selection, plots, and paper audit.

Evaluates five trained candidates and an always-positive baseline on the untouched
20% ILPD test split, selecting the serving model from repeated CV only.
"""

from datetime import datetime, timezone
import json
import math
from pathlib import Path
import platform
from typing import Any

import joblib
import imblearn
import matplotlib
import numpy as np
import pandas as pd
import sklearn
from sklearn.metrics import (
    classification_report,
    confusion_matrix,
    precision_recall_curve,
    roc_curve,
)
import xgboost
import shap
from sklearn.dummy import DummyClassifier

from ml.src.preprocessing import (
    FEATURE_COLUMNS,
    RANDOM_STATE,
    RAW_ILPD_PATH,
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
)

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ARTIFACTS_PLOTS_DIR = ROOT_DIR / "ml" / "artifacts" / "plots"
ARTIFACTS_METADATA_DIR = ROOT_DIR / "ml" / "artifacts" / "metadata"

MODEL_ORDER = [
    ("logistic_regression", "Logistic Regression"),
    ("random_forest", "Random Forest"),
    ("xgboost", "XGBoost"),
    ("hybrid_ensemble", "Hybrid Soft-Voting Ensemble"),
    ("stacking", "Stacking Classifier"),
    ("always_positive_baseline", "Always-Positive Dummy Baseline"),
]


def verify_paper_confusion_matrix() -> dict[str, Any]:
    """Verify paper's reported metrics against its stated confusion matrix (TP=64, TN=22, FP=11, FN=17)."""
    tp, tn, fp, fn = 64, 22, 11, 17
    total = tp + tn + fp + fn
    calc_acc = (tp + tn) / total
    calc_prec = tp / (tp + fp)
    calc_rec = tp / (tp + fn)
    calc_f1 = 2 * calc_prec * calc_rec / (calc_prec + calc_rec)

    paper_reported = {
        "accuracy": 0.9200,
        "precision": 0.9200,
        "recall": 0.9180,
        "f1_score": 0.9190,
    }
    calculated = {
        "accuracy": round(calc_acc, 4),
        "precision": round(calc_prec, 4),
        "recall": round(calc_rec, 4),
        "f1_score": round(calc_f1, 4),
    }

    return {
        "stated_confusion_matrix": {"TP": tp, "TN": tn, "FP": fp, "FN": fn, "total": total},
        "paper_reported_metrics": paper_reported,
        "calculated_from_confusion_matrix": calculated,
        "discrepancy_detected": True,
        "note": (
            "The paper's reported metrics (92.00% acc / 92.00% prec / 91.80% rec / 91.90% F1) "
            "do not match its own confusion matrix (TP=64, TN=22, FP=11, FN=17 on n=114), which "
            "mathematically yields 75.44% accuracy, 85.33% precision, 79.01% recall, and 82.05% F1."
        ),
    }


def evaluate_all_models(random_state: int = RANDOM_STATE) -> dict[str, Any]:
    """Evaluate trained pipelines and an always-positive baseline on the held-out test set."""
    raw_df = load_raw_ilpd(RAW_ILPD_PATH)
    clean_df, data_summary = deduplicate_ilpd(raw_df)
    X_train, X_test, y_train, y_test = split_ilpd_train_test(
        clean_df, random_state=random_state
    )
    y_test_bin = encode_binary_target(y_test)

    ARTIFACTS_METRICS_DIR.mkdir(parents=True, exist_ok=True)
    ARTIFACTS_PLOTS_DIR.mkdir(parents=True, exist_ok=True)
    ARTIFACTS_METADATA_DIR.mkdir(parents=True, exist_ok=True)

    comparison_rows: list[dict[str, Any]] = []
    detailed_models: dict[str, Any] = {}
    roc_curves: list[tuple[str, np.ndarray, np.ndarray, float]] = []
    pr_curves: list[tuple[str, np.ndarray, np.ndarray, float]] = []
    confusion_matrices: list[tuple[str, np.ndarray]] = []

    cv_reports: dict[str, dict[str, Any]] = {}
    for model_key, display_name in MODEL_ORDER:
        if model_key == "always_positive_baseline":
            baseline = DummyClassifier(strategy="constant", constant=1)
            baseline_cv = repeated_oof_validation(
                baseline,
                X_train,
                y_train_bin.to_numpy(),
                random_state=random_state,
            )
            cv_reports[model_key] = {
                "cv_metrics": baseline_cv["fold_metrics"],
                "oof_metrics": probability_metrics(
                    y_train_bin.to_numpy(),
                    baseline_cv["oof_probabilities"],
                ),
                "thresholds": {"decision": 0.5},
            }
            pipe = baseline.fit(X_train, encode_binary_target(y_train))
            y_prob = np.ones(len(X_test), dtype=float)
            decision_threshold = 0.5
            cv_info = cv_reports[model_key]
        else:
            model_path = ARTIFACTS_MODELS_DIR / f"{model_key}_pipeline.pkl"
            cv_path = ARTIFACTS_METRICS_DIR / f"{model_key}_cv.json"
            if not model_path.is_file():
                raise FileNotFoundError(f"Trained pipeline not found: {model_path}")
            if not cv_path.is_file():
                raise FileNotFoundError(f"Repeated-CV report not found: {cv_path}; retrain {model_key}.")

            pipe = joblib.load(model_path)
            cv_info = json.loads(cv_path.read_text(encoding="utf-8"))
            cv_reports[model_key] = cv_info
            if "thresholds" not in cv_info or "decision" not in cv_info["thresholds"]:
                raise ValueError(
                    f"OOF thresholds are missing from {cv_path}; retrain {model_key} before evaluation."
                )
            decision_threshold = float(cv_info["thresholds"]["decision"])
            class_1_idx = list(pipe.classes_).index(1)
            y_prob = pipe.predict_proba(X_test)[:, class_1_idx]

        y_pred = (y_prob >= decision_threshold).astype(int)
        test_metrics = probability_metrics(y_test_bin.to_numpy(), y_prob, decision_threshold)
        confidence_intervals = bootstrap_confidence_intervals(
            y_test_bin.to_numpy(),
            y_prob,
            decision_threshold,
            n_resamples=BOOTSTRAP_RESAMPLES,
            random_state=random_state,
        )
        test_metrics["confidence_intervals_95"] = confidence_intervals
        test_metrics["calibration_bins"] = calibration_bins(y_test_bin.to_numpy(), y_prob)

        # Explicitly order labels [0, 1] -> [[TN, FP], [FN, TP]]
        cm = confusion_matrix(y_test_bin, y_pred, labels=[0, 1])
        tn, fp, fn, tp = [int(v) for v in cm.ravel()]

        cls_report = classification_report(
            y_test_bin,
            y_pred,
            target_names=["Non-Liver (Selector 2)", "Liver Disease (Selector 1)"],
            output_dict=True,
            zero_division=0,
        )

        row = {
            "model_key": model_key,
            "model_name": display_name,
            "cv_roc_auc_mean": cv_info.get("cv_metrics", {}).get("roc_auc", {}).get("mean"),
            "decision_threshold": decision_threshold,
            "test_accuracy": test_metrics["accuracy"],
            "test_balanced_accuracy": test_metrics["balanced_accuracy"],
            "test_precision": test_metrics["precision"],
            "test_recall": test_metrics["recall"],
            "test_specificity": test_metrics["specificity"],
            "test_f1": test_metrics["f1"],
            "test_mcc": test_metrics["mcc"],
            "test_roc_auc": test_metrics["roc_auc"],
            "test_pr_auc": test_metrics["pr_auc"],
            "test_brier_score": test_metrics["brier_score"],
            "TP": tp,
            "TN": tn,
            "FP": fp,
            "FN": fn,
        }
        comparison_rows.append(row)

        detailed_models[model_key] = {
            **row,
            "confusion_matrix_tn_fp_fn_tp": [[tn, fp], [fn, tp]],
            "classification_report": cls_report,
            "test_metrics": test_metrics,
            "test_confidence_intervals_95": confidence_intervals,
            "cv_metrics": cv_info.get("cv_metrics", {}),
            "oof_metrics": cv_info.get("oof_metrics", {}),
        }

        fpr, tpr, _ = roc_curve(y_test_bin, y_prob)
        roc_curves.append((display_name, fpr, tpr, float(test_metrics["roc_auc"])))

        p_curve, r_curve, _ = precision_recall_curve(y_test_bin, y_prob)
        pr_curves.append((display_name, r_curve, p_curve, float(test_metrics["pr_auc"])))

        confusion_matrices.append((display_name, cm))

    # 1. Save CSV & JSON metrics
    comparison_df = pd.DataFrame(comparison_rows)
    comparison_csv_path = ARTIFACTS_METRICS_DIR / "model_comparison.csv"
    comparison_df.to_csv(comparison_csv_path, index=False)

    paper_audit = verify_paper_confusion_matrix()

    evaluation_payload = {
        "dataset": "Indian Liver Patient Dataset (UCI ID: 225)",
        "dataset_summary": data_summary,
        "train_rows": int(len(X_train)),
        "test_rows": int(len(X_test)),
        "test_positive_class_1": int(y_test_bin.sum()),
        "test_negative_class_0": int((1 - y_test_bin).sum()),
        "positive_label_meaning": "Selector 1 (Liver-disease class in ILPD)",
        "models": detailed_models,
        "paper_confusion_matrix_audit": paper_audit,
        "package_versions": {
            "python": platform.python_version(),
            "scikit_learn": sklearn.__version__,
            "xgboost": xgboost.__version__,
            "imbalanced_learn": imblearn.__version__,
            "shap": shap.__version__,
            "matplotlib": matplotlib.__version__,
            "pandas": pd.__version__,
            "numpy": np.__version__,
            "joblib": joblib.__version__,
        },
        "evaluated_at_utc": datetime.now(timezone.utc).isoformat(),
    }
    candidate_keys = [key for key, _ in MODEL_ORDER if key != "always_positive_baseline"]
    selected_key = max(
        candidate_keys,
        key=lambda key: float(cv_reports[key]["cv_metrics"]["roc_auc"]["mean"]),
    )
    selected_cv_report = cv_reports[selected_key]
    selected_model = {
        "model_key": selected_key,
        "artifact_path": f"ml/artifacts/models/{selected_key}_pipeline.pkl",
        "selection_metric": "Repeated stratified CV mean ROC-AUC",
        "cv_roc_auc_mean": float(selected_cv_report["cv_metrics"]["roc_auc"]["mean"]),
        "cv_roc_auc_std": float(selected_cv_report["cv_metrics"]["roc_auc"]["std"]),
        "thresholds": selected_cv_report["thresholds"],
        "selected_without_using_test_set": True,
        "candidate_cv_roc_auc": {
            key: float(cv_reports[key]["cv_metrics"]["roc_auc"]["mean"])
            for key in candidate_keys
        },
    }
    evaluation_payload["selected_model"] = selected_model
    selected_model_path = ARTIFACTS_METADATA_DIR / "selected_model.json"
    selected_model_path.write_text(json.dumps(selected_model, indent=2), encoding="utf-8")

    eval_json_path = ARTIFACTS_METRICS_DIR / "evaluation_results.json"
    serialized_evaluation = json.dumps(evaluation_payload, indent=2)
    eval_json_path.write_text(serialized_evaluation, encoding="utf-8")
    (ARTIFACTS_METRICS_DIR / "metrics.json").write_text(
        serialized_evaluation,
        encoding="utf-8",
    )

    # 2. Generate plots
    _plot_confusion_matrices(confusion_matrices, ARTIFACTS_PLOTS_DIR / "confusion_matrices.png")
    _plot_roc_comparison(roc_curves, ARTIFACTS_PLOTS_DIR / "roc_comparison.png")
    _plot_pr_comparison(pr_curves, ARTIFACTS_PLOTS_DIR / "pr_comparison.png")
    _plot_feature_importances(ARTIFACTS_PLOTS_DIR / "feature_importance.png")

    # 3. Save model_metadata.json
    ensemble_cv = json.loads(
        (ARTIFACTS_METRICS_DIR / "hybrid_ensemble_cv.json").read_text(encoding="utf-8")
    )
    metadata = {
        "project": "Jaundice AI",
        "model_version": "3.0.0-selected-research",
        "dataset": "Indian Liver Patient Dataset (UCI ID: 225)",
        "feature_columns": FEATURE_COLUMNS,
        "target_column": "Selector",
        "class_mapping": {
            "1": "Liver Disease Class (Selector 1)",
            "2": "Non-Liver-Disease Class (Selector 2)",
        },
        "binary_encoding": {"Selector 1": 1, "Selector 2": 0},
        "random_state": random_state,
        "selected_model": selected_model,
        "ensemble_weights": ensemble_cv["weights_used"],
        "cv_metrics_ensemble": ensemble_cv["cv_metrics"],
        "cv_metrics_selected": selected_cv_report["cv_metrics"],
        "oof_metrics_selected": selected_cv_report["oof_metrics"],
        "always_positive_baseline_cv_metrics": cv_reports["always_positive_baseline"]["cv_metrics"],
        "test_comparison": comparison_rows,
        "package_versions": evaluation_payload["package_versions"],
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
    }
    metadata_path = ARTIFACTS_METADATA_DIR / "model_metadata.json"
    metadata_path.write_text(json.dumps(metadata, indent=2), encoding="utf-8")

    return evaluation_payload


def _plot_confusion_matrices(items: list[tuple[str, np.ndarray]], out_path: Path) -> None:
    ncols = 3
    nrows = math.ceil(len(items) / ncols)
    fig, axes = plt.subplots(nrows, ncols, figsize=(5 * ncols, 4 * nrows), squeeze=False)
    for ax, (name, cm) in zip(axes.flat, items):
        ax.imshow(cm, cmap="Blues")
        ax.set_title(name)
        ax.set_xticks([0, 1], labels=["Pred 0 (Sel 2)", "Pred 1 (Sel 1)"])
        ax.set_yticks([0, 1], labels=["True 0 (Sel 2)", "True 1 (Sel 1)"])
        for i in range(2):
            for j in range(2):
                ax.text(j, i, str(cm[i, j]), ha="center", va="center", color="black", fontsize=12)
    for ax in list(axes.flat)[len(items) :]:
        ax.set_visible(False)
    plt.tight_layout()
    fig.savefig(out_path, dpi=150)
    plt.close(fig)


def _plot_roc_comparison(
    curves: list[tuple[str, np.ndarray, np.ndarray, float]], out_path: Path
) -> None:
    fig, ax = plt.subplots(figsize=(7.5, 5.5))
    for name, fpr, tpr, auc_val in curves:
        ax.plot(fpr, tpr, linewidth=2, label=f"{name} (AUC = {auc_val:.4f})")
    ax.plot([0, 1], [0, 1], linestyle="--", color="gray", label="Random Baseline")
    ax.set_title("ROC Curve Comparison (Held-Out ILPD Test Split, n=114)")
    ax.set_xlabel("False Positive Rate")
    ax.set_ylabel("True Positive Rate")
    ax.legend(loc="lower right")
    plt.tight_layout()
    fig.savefig(out_path, dpi=150)
    plt.close(fig)


def _plot_pr_comparison(
    curves: list[tuple[str, np.ndarray, np.ndarray, float]], out_path: Path
) -> None:
    fig, ax = plt.subplots(figsize=(7.5, 5.5))
    for name, recall, precision, ap_val in curves:
        ax.plot(recall, precision, linewidth=2, label=f"{name} (AP = {ap_val:.4f})")
    ax.set_title("Precision-Recall Comparison (Held-Out ILPD Test Split, n=114)")
    ax.set_xlabel("Recall")
    ax.set_ylabel("Precision")
    ax.legend(loc="lower left")
    plt.tight_layout()
    fig.savefig(out_path, dpi=150)
    plt.close(fig)


def _plot_feature_importances(out_path: Path) -> None:
    rf_pipe = joblib.load(ARTIFACTS_MODELS_DIR / "random_forest_pipeline.pkl")
    xgb_pipe = joblib.load(ARTIFACTS_MODELS_DIR / "xgboost_pipeline.pkl")

    names = list(rf_pipe.named_steps["preprocessor"].get_feature_names_out())
    rf_imp = rf_pipe.named_steps["classifier"].feature_importances_
    xgb_imp = xgb_pipe.named_steps["classifier"].feature_importances_

    df = pd.DataFrame({"feature": names, "Random Forest": rf_imp, "XGBoost": xgb_imp}).sort_values(
        "XGBoost", ascending=True
    )

    fig, ax = plt.subplots(figsize=(9, 5.5))
    y_pos = np.arange(len(df))
    height = 0.38
    ax.barh(y_pos - height / 2, df["Random Forest"], height=height, label="Random Forest")
    ax.barh(y_pos + height / 2, df["XGBoost"], height=height, label="XGBoost")
    ax.set_yticks(y_pos, labels=df["feature"])
    ax.set_title("Tree Feature Importances (Transformed ILPD Features)")
    ax.set_xlabel("Importance")
    ax.legend()
    plt.tight_layout()
    fig.savefig(out_path, dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    summary = evaluate_all_models()
    print(json.dumps({"models": list(summary["models"].values()), "paper_audit": summary["paper_confusion_matrix_audit"]}, indent=2))
