"""Repeated stratified validation and training-only threshold selection."""

from __future__ import annotations

from typing import Any

import numpy as np
from sklearn.base import clone
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    balanced_accuracy_score,
    brier_score_loss,
    confusion_matrix,
    f1_score,
    matthews_corrcoef,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import RepeatedStratifiedKFold

DEFAULT_THRESHOLD = 0.5
N_SPLITS = 5
N_REPEATS = 3
BOOTSTRAP_RESAMPLES = 1000


def probability_metrics(
    y_true: np.ndarray,
    y_probability: np.ndarray,
    threshold: float = DEFAULT_THRESHOLD,
) -> dict[str, Any]:
    """Calculate threshold and probability metrics for Selector-1 probability."""
    raw_truth = np.asarray(y_true)
    probability = np.asarray(y_probability, dtype=float)
    if (
        raw_truth.ndim != 1
        or probability.ndim != 1
        or len(raw_truth) != len(probability)
    ):
        raise ValueError("Labels and probabilities must be equal-length one-dimensional arrays.")
    if len(raw_truth) == 0 or not np.isin(raw_truth, [0, 1]).all():
        raise ValueError("Labels must be a non-empty array containing only 0 and 1.")
    truth = raw_truth.astype(int)
    if not np.isfinite(probability).all() or ((probability < 0) | (probability > 1)).any():
        raise ValueError("Probabilities must be finite values between 0 and 1.")
    if not np.isfinite(threshold) or not 0 <= threshold <= 1:
        raise ValueError("Decision threshold must be between 0 and 1.")

    predicted = (probability >= threshold).astype(int)
    tn, fp, fn, tp = (int(value) for value in confusion_matrix(truth, predicted, labels=[0, 1]).ravel())
    specificity = tn / (tn + fp) if tn + fp else 0.0
    return {
        "accuracy": float(accuracy_score(truth, predicted)),
        "balanced_accuracy": float(balanced_accuracy_score(truth, predicted)),
        "precision": float(precision_score(truth, predicted, zero_division=0)),
        "recall": float(recall_score(truth, predicted, zero_division=0)),
        "specificity": float(specificity),
        "f1": float(f1_score(truth, predicted, zero_division=0)),
        "mcc": float(matthews_corrcoef(truth, predicted)),
        "roc_auc": float(roc_auc_score(truth, probability)) if len(np.unique(truth)) == 2 else None,
        "pr_auc": float(average_precision_score(truth, probability)),
        "brier_score": float(brier_score_loss(truth, probability)),
        "confusion_matrix": {
            "tn": tn,
            "fp": fp,
            "fn": fn,
            "tp": tp,
        },
    }


def bootstrap_confidence_intervals(
    y_true: np.ndarray,
    y_probability: np.ndarray,
    threshold: float,
    *,
    n_resamples: int = BOOTSTRAP_RESAMPLES,
    random_state: int = 42,
) -> dict[str, dict[str, float]]:
    """Estimate stratified percentile 95% CIs, preserving both class counts."""
    raw_truth = np.asarray(y_true)
    probability = np.asarray(y_probability, dtype=float)
    if n_resamples < 1:
        raise ValueError("n_resamples must be positive.")
    if (
        raw_truth.ndim != 1
        or len(raw_truth) != len(probability)
        or len(raw_truth) == 0
        or not np.isin(raw_truth, [0, 1]).all()
    ):
        raise ValueError("Labels and probabilities must be non-empty and equal length.")
    truth = raw_truth.astype(int)
    probability_metrics(truth, probability, threshold)
    positive = np.flatnonzero(truth == 1)
    negative = np.flatnonzero(truth == 0)
    if not len(positive) or not len(negative):
        raise ValueError("Bootstrap intervals require both positive and negative labels.")

    rng = np.random.default_rng(random_state)
    metric_names = (
        "accuracy",
        "balanced_accuracy",
        "precision",
        "recall",
        "specificity",
        "f1",
        "mcc",
        "roc_auc",
        "pr_auc",
        "brier_score",
    )
    samples = {name: [] for name in metric_names}
    for _ in range(n_resamples):
        indices = np.concatenate(
            [
                rng.choice(negative, size=len(negative), replace=True),
                rng.choice(positive, size=len(positive), replace=True),
            ]
        )
        metrics = probability_metrics(truth[indices], probability[indices], threshold)
        for name in metric_names:
            samples[name].append(metrics[name])

    return {
        name: {
            "lower": float(np.percentile(values, 2.5)),
            "upper": float(np.percentile(values, 97.5)),
        }
        for name, values in samples.items()
    }


def select_balanced_accuracy_threshold(
    y_true: np.ndarray,
    y_probability: np.ndarray,
) -> float:
    """Choose a threshold maximizing balanced accuracy on OOF training scores."""
    candidates = np.unique(np.concatenate(([0.0], y_probability, [1.0])))
    scores = [
        probability_metrics(y_true, y_probability, float(candidate))["balanced_accuracy"]
        for candidate in candidates
    ]
    best_score = max(scores)
    tied = [
        float(candidate)
        for candidate, score in zip(candidates, scores)
        if np.isclose(score, best_score)
    ]
    return min(tied, key=lambda value: (abs(value - DEFAULT_THRESHOLD), value))


def select_probability_band_cut_points(y_probability: np.ndarray) -> dict[str, float]:
    """Choose empirical one-third/two-third score quantile boundaries from OOF scores."""
    probability = np.asarray(y_probability, dtype=float)
    if (
        probability.ndim != 1
        or not len(probability)
        or not np.isfinite(probability).all()
        or ((probability < 0) | (probability > 1)).any()
    ):
        raise ValueError("OOF probabilities must be finite values between 0 and 1.")
    unique, counts = np.unique(probability, return_counts=True)
    if len(unique) < 3:
        raise ValueError("At least three distinct OOF probability values are required for bands.")

    cumulative = np.cumsum(counts)
    first_boundary = int(np.searchsorted(cumulative, len(probability) / 3, side="left"))
    second_boundary = int(np.searchsorted(cumulative, 2 * len(probability) / 3, side="left"))
    first_boundary = min(max(first_boundary, 0), len(unique) - 3)
    second_boundary = min(max(second_boundary, first_boundary + 1), len(unique) - 2)

    return {
        "low_moderate": float((unique[first_boundary] + unique[first_boundary + 1]) / 2),
        "moderate_high": float((unique[second_boundary] + unique[second_boundary + 1]) / 2),
    }


def repeated_oof_validation(
    estimator: Any,
    X: Any,
    y: np.ndarray,
    *,
    random_state: int = 42,
    n_splits: int = N_SPLITS,
    n_repeats: int = N_REPEATS,
) -> dict[str, Any]:
    """Return repeated stratified fold scores and per-row averaged OOF probabilities."""
    raw_labels = np.asarray(y)
    if raw_labels.ndim != 1 or not np.isin(raw_labels, [0, 1]).all():
        raise ValueError("Repeated stratified CV labels must contain only 0 and 1.")
    labels = raw_labels.astype(int)
    if len(X) != len(labels):
        raise ValueError("Feature rows and labels must have equal length.")
    if n_splits < 2 or n_repeats < 1:
        raise ValueError("Repeated stratified CV requires at least two folds and one repeat.")
    if np.min(np.bincount(labels, minlength=2)) < n_splits:
        raise ValueError("Each class must contain at least n_splits observations.")
    cv = RepeatedStratifiedKFold(
        n_splits=n_splits,
        n_repeats=n_repeats,
        random_state=random_state,
    )
    oof_probability_sum = np.zeros(len(labels), dtype=float)
    oof_prediction_count = np.zeros(len(labels), dtype=int)
    fold_metrics: list[dict[str, Any]] = []
    for train_indices, validation_indices in cv.split(X, labels):
        fitted = clone(estimator)
        fitted.fit(X.iloc[train_indices], labels[train_indices])
        class_index = list(fitted.classes_).index(1)
        probability = fitted.predict_proba(X.iloc[validation_indices])[:, class_index]
        oof_probability_sum[validation_indices] += probability
        oof_prediction_count[validation_indices] += 1
        fold_metrics.append(probability_metrics(labels[validation_indices], probability))

    if not np.all(oof_prediction_count == n_repeats):
        raise RuntimeError("Repeated CV did not produce the expected OOF predictions per row.")
    oof_probability = oof_probability_sum / oof_prediction_count
    metric_names = (
        "accuracy",
        "balanced_accuracy",
        "precision",
        "recall",
        "specificity",
        "f1",
        "mcc",
        "roc_auc",
        "pr_auc",
        "brier_score",
    )
    fold_summary = {
        name: {
            "mean": float(np.mean([fold[name] for fold in fold_metrics])),
            "std": float(np.std([fold[name] for fold in fold_metrics], ddof=1)),
        }
        for name in metric_names
    }
    return {
        "fold_metrics": fold_summary,
        "oof_probabilities": oof_probability,
        "oof_metrics_at_default_threshold": probability_metrics(labels, oof_probability),
        "fold_count": len(fold_metrics),
        "n_splits": n_splits,
        "n_repeats": n_repeats,
    }


def calibration_bins(
    y_true: np.ndarray,
    y_probability: np.ndarray,
    *,
    n_bins: int = 10,
) -> list[dict[str, float | int]]:
    """Return non-empty equal-width reliability-curve bins."""
    raw_truth = np.asarray(y_true)
    probability = np.asarray(y_probability, dtype=float)
    if (
        n_bins < 1
        or raw_truth.ndim != 1
        or len(raw_truth) != len(probability)
        or not len(raw_truth)
        or not np.isin(raw_truth, [0, 1]).all()
        or not np.isfinite(probability).all()
        or ((probability < 0) | (probability > 1)).any()
    ):
        raise ValueError("Calibration bins require matching non-empty arrays and positive n_bins.")
    truth = raw_truth.astype(int)
    probability_metrics(truth, probability)
    edges = np.linspace(0.0, 1.0, n_bins + 1)
    bins: list[dict[str, float | int]] = []
    for index in range(n_bins):
        mask = (probability >= edges[index]) & (
            (probability <= edges[index + 1]) if index == n_bins - 1 else (probability < edges[index + 1])
        )
        if mask.any():
            bins.append(
                {
                    "lower_bound": float(edges[index]),
                    "upper_bound": float(edges[index + 1]),
                    "mean_predicted_probability": float(np.mean(probability[mask])),
                    "observed_positive_rate": float(np.mean(truth[mask])),
                    "count": int(mask.sum()),
                }
            )
    return bins
