"""Tests for repeated OOF validation, metrics, thresholds, and calibration."""

import numpy as np
import pandas as pd
import pytest
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from ml.src.validation import (
    bootstrap_confidence_intervals,
    calibration_bins,
    probability_metrics,
    repeated_oof_validation,
    select_balanced_accuracy_threshold,
    select_probability_band_cut_points,
)


def _sample():
    rng = np.random.default_rng(42)
    features = pd.DataFrame(rng.normal(size=(100, 3)), columns=["a", "b", "c"])
    labels = ((features["a"] + 0.5 * features["b"]) > 0).astype(int).to_numpy()
    return features, labels


def test_repeated_oof_predictions_cover_each_row_and_report_fold_spread():
    features, labels = _sample()
    result = repeated_oof_validation(
        make_pipeline(StandardScaler(), LogisticRegression()),
        features,
        labels,
    )

    assert result["n_splits"] == 5
    assert result["n_repeats"] == 3
    assert result["fold_count"] == 15
    assert result["oof_probabilities"].shape == (100,)
    assert np.isfinite(result["oof_probabilities"]).all()
    assert "mean" in result["fold_metrics"]["roc_auc"]
    assert "std" in result["fold_metrics"]["roc_auc"]


def test_metrics_include_requested_classification_and_probability_outputs():
    truth = np.array([0, 0, 1, 1])
    probability = np.array([0.1, 0.8, 0.7, 0.9])
    result = probability_metrics(truth, probability, threshold=0.5)

    assert result["confusion_matrix"] == {"tn": 1, "fp": 1, "fn": 0, "tp": 2}
    assert result["specificity"] == 0.5
    assert result["mcc"] > 0
    assert 0 <= result["brier_score"] <= 1
    assert 0 <= result["roc_auc"] <= 1
    assert 0 <= result["pr_auc"] <= 1


def test_threshold_and_probability_bands_are_selected_from_supplied_oof_scores():
    truth = np.array([0, 0, 0, 0, 1, 1, 1, 1])
    probability = np.array([0.05, 0.15, 0.25, 0.35, 0.65, 0.75, 0.85, 0.95])

    threshold = select_balanced_accuracy_threshold(truth, probability)
    bands = select_probability_band_cut_points(probability)

    assert threshold == 0.5
    assert 0 < bands["low_moderate"] < bands["moderate_high"] < 1


def test_bootstrap_intervals_and_calibration_bins_are_well_formed():
    truth = np.array([0, 0, 1, 1, 0, 1])
    probability = np.array([0.1, 0.3, 0.7, 0.9, 0.4, 0.8])
    intervals = bootstrap_confidence_intervals(
        truth,
        probability,
        0.5,
        n_resamples=100,
    )
    bins = calibration_bins(truth, probability, n_bins=5)

    assert intervals["roc_auc"]["lower"] <= intervals["roc_auc"]["upper"]
    assert intervals["brier_score"]["lower"] <= intervals["brier_score"]["upper"]
    assert sum(item["count"] for item in bins) == len(truth)
    assert all(0 <= item["observed_positive_rate"] <= 1 for item in bins)


@pytest.mark.parametrize(
    "truth,probability,threshold",
    [
        (np.array([0, 1]), np.array([0.1]), 0.5),
        (np.array([0, 2]), np.array([0.1, 0.9]), 0.5),
        (np.array([0, 1]), np.array([0.1, 0.9]), 1.1),
    ],
)
def test_probability_metrics_reject_invalid_inputs(truth, probability, threshold):
    with pytest.raises(ValueError):
        probability_metrics(truth, probability, threshold)
