"""Automated Phase 7 held-out evaluation & paper confusion matrix tests."""

import json

import pandas as pd

from ml.src.evaluate import (
    ARTIFACTS_METADATA_DIR,
    ARTIFACTS_PLOTS_DIR,
    verify_paper_confusion_matrix,
)
from ml.src.train_models import ARTIFACTS_METRICS_DIR


def test_paper_confusion_matrix_math_and_discrepancy():
    audit = verify_paper_confusion_matrix()
    calc = audit["calculated_from_confusion_matrix"]
    assert audit["stated_confusion_matrix"]["total"] == 114
    assert calc["accuracy"] == 0.7544
    assert calc["precision"] == 0.8533
    assert calc["recall"] == 0.7901
    assert calc["f1_score"] == 0.8205
    assert audit["discrepancy_detected"] is True


def test_evaluation_artifacts_exist_and_cover_all_models_and_baseline():
    eval_path = ARTIFACTS_METRICS_DIR / "evaluation_results.json"
    metrics_path = ARTIFACTS_METRICS_DIR / "metrics.json"
    csv_path = ARTIFACTS_METRICS_DIR / "model_comparison.csv"
    meta_path = ARTIFACTS_METADATA_DIR / "model_metadata.json"
    selected_path = ARTIFACTS_METADATA_DIR / "selected_model.json"

    assert eval_path.is_file()
    assert metrics_path.is_file()
    assert csv_path.is_file()
    assert meta_path.is_file()
    assert selected_path.is_file()

    for plot_name in (
        "confusion_matrices.png",
        "roc_comparison.png",
        "pr_comparison.png",
        "feature_importance.png",
    ):
        assert (ARTIFACTS_PLOTS_DIR / plot_name).is_file()

    eval_data = json.loads(eval_path.read_text(encoding="utf-8"))
    assert eval_data["test_rows"] == 114
    assert eval_data["test_positive_class_1"] == 81
    assert eval_data["test_negative_class_0"] == 33

    expected_keys = {
        "logistic_regression",
        "random_forest",
        "xgboost",
        "hybrid_ensemble",
        "stacking",
        "always_positive_baseline",
    }
    assert set(eval_data["models"].keys()) == expected_keys

    for key in expected_keys:
        m = eval_data["models"][key]
        assert m["TP"] + m["TN"] + m["FP"] + m["FN"] == 114
        assert m["TP"] + m["FN"] == 81
        assert m["TN"] + m["FP"] == 33
        assert 0.0 <= m["test_roc_auc"] <= 1.0
        assert 0.0 <= m["test_balanced_accuracy"] <= 1.0
        assert 0.0 <= m["test_specificity"] <= 1.0
        assert "test_brier_score" in m
        roc_auc_ci = m["test_metrics"]["confidence_intervals_95"]["roc_auc"]
        assert roc_auc_ci["lower"] <= roc_auc_ci["upper"]
        assert len(m["test_metrics"]["calibration_bins"]) > 0

    df = pd.read_csv(csv_path)
    assert len(df) == 6

    selected = json.loads(selected_path.read_text(encoding="utf-8"))
    candidates = {
        key: data["cv_metrics"]["roc_auc"]["mean"]
        for key, data in eval_data["models"].items()
        if key != "always_positive_baseline"
    }
    assert selected["model_key"] == max(candidates, key=candidates.get)
    assert selected["selected_without_using_test_set"] is True
