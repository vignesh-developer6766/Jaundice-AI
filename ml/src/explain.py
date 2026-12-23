"""Model-agnostic SHAP explainability for the CV-selected Jaundice AI pipeline.

Uses shap.ExactExplainer in Selector-1 probability space, preserving additivity:
    base_value + sum(shap_values) == selected_pipeline.predict_proba(X)[:, 1]
"""

import json
from pathlib import Path
from typing import Any

import joblib
import matplotlib
import numpy as np
import pandas as pd
import shap

from ml.src.evaluate import ARTIFACTS_METADATA_DIR, ARTIFACTS_PLOTS_DIR
from ml.src.preprocessing import (
    FEATURE_COLUMNS,
    RANDOM_STATE,
    RAW_ILPD_PATH,
    deduplicate_ilpd,
    load_raw_ilpd,
    split_ilpd_train_test,
)
from ml.src.train_models import ARTIFACTS_MODELS_DIR

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

SHAP_BACKGROUND_PATH = ARTIFACTS_METADATA_DIR / "shap_background.npy"
SHAP_RAW_BACKGROUND_PATH = ARTIFACTS_METADATA_DIR / "shap_background_raw.csv"
SHAP_GLOBAL_PATH = ARTIFACTS_METADATA_DIR / "shap_global_summary.json"
SELECTED_MODEL_METADATA_PATH = ARTIFACTS_METADATA_DIR / "selected_model.json"
HYBRID_MODEL_PATH = ARTIFACTS_MODELS_DIR / "hybrid_ensemble_pipeline.pkl"


def load_selected_pipeline() -> Any:
    """Load the selected model artifact declared by evaluation metadata."""
    if not SELECTED_MODEL_METADATA_PATH.is_file():
        raise FileNotFoundError(
            f"Selected-model metadata is missing: {SELECTED_MODEL_METADATA_PATH}; "
            "run ml.src.evaluate after training first."
        )
    metadata = json.loads(SELECTED_MODEL_METADATA_PATH.read_text(encoding="utf-8"))
    artifact_path = metadata.get("artifact_path")
    if not isinstance(artifact_path, str) or not artifact_path:
        raise ValueError(f"Selected-model artifact path is invalid in {SELECTED_MODEL_METADATA_PATH}.")
    pipeline_path = ARTIFACTS_MODELS_DIR.parent.parent.parent / artifact_path
    if not pipeline_path.is_file():
        raise FileNotFoundError(f"Selected model artifact not found: {pipeline_path}")
    return joblib.load(pipeline_path)


def clean_transformed_feature_names(raw_names: list[str]) -> list[str]:
    """Strip ColumnTransformer prefixes ('num__', 'cat__') for display."""
    cleaned: list[str] = []
    for name in raw_names:
        if name.startswith("num__"):
            cleaned.append(name[len("num__") :])
        elif name.startswith("cat__"):
            cleaned.append(name[len("cat__") :])
        else:
            cleaned.append(name)
    return cleaned


def aggregate_to_ilpd_features(
    transformed_names: list[str],
    shap_row: np.ndarray,
    raw_row: pd.Series,
) -> list[dict[str, Any]]:
    """Aggregate one-hot Gender Shapley values into the 10 raw ILPD features.

    Because Shapley values are additive, summing Gender_Female and Gender_Male
    preserves exact probability additivity against the raw Gender input.
    """
    value_by_name = dict(zip(transformed_names, shap_row.tolist()))
    contributions: list[dict[str, Any]] = []

    for col in FEATURE_COLUMNS:
        if col == "Gender":
            if "Gender_Female" in value_by_name or "Gender_Male" in value_by_name:
                shap_val = float(
                    value_by_name.get("Gender_Female", 0.0)
                    + value_by_name.get("Gender_Male", 0.0)
                )
            else:
                shap_val = float(value_by_name[col])
            raw_val: Any = str(raw_row[col])
        else:
            shap_val = float(value_by_name[col])
            raw_val = float(raw_row[col]) if pd.notna(raw_row[col]) else None

        contributions.append(
            {
                "feature": col,
                "value": raw_val,
                "shap_value": round(shap_val, 6),
                "abs_shap": round(abs(shap_val), 6),
                "direction": "positive" if shap_val >= 0 else "negative",
            }
        )

    contributions.sort(key=lambda item: item["abs_shap"], reverse=True)
    for rank, item in enumerate(contributions, start=1):
        item["rank"] = rank
    return contributions


def build_exact_ensemble_explainer(
    pipeline: Any,
    background_transformed: np.ndarray,
) -> shap.ExactExplainer:
    """Create ExactExplainer targeting Selector 1 (class index 1) probability."""
    voting = pipeline.named_steps["classifier"]
    class_1_idx = list(pipeline.classes_).index(1)

    def predict_class_1_prob(x_transformed: np.ndarray) -> np.ndarray:
        return voting.predict_proba(x_transformed)[:, class_1_idx]

    masker = shap.maskers.Independent(
        background_transformed, max_samples=len(background_transformed)
    )
    return shap.ExactExplainer(predict_class_1_prob, masker)


def build_raw_feature_explainer(
    pipeline: Any,
    background: pd.DataFrame,
) -> shap.ExactExplainer:
    """Explain a raw-feature estimator (the stacking model) in probability space."""
    class_1_idx = list(pipeline.classes_).index(1)

    def predict_class_1_prob(values: np.ndarray) -> np.ndarray:
        rows = pd.DataFrame(values, columns=FEATURE_COLUMNS)
        return pipeline.predict_proba(rows)[:, class_1_idx]

    masker = shap.maskers.Independent(background.to_numpy(), max_samples=len(background))
    return shap.ExactExplainer(predict_class_1_prob, masker)


def explain_single_patient(
    patient_df: pd.DataFrame,
    pipeline: Any | None = None,
    background_transformed: np.ndarray | pd.DataFrame | None = None,
) -> dict[str, Any]:
    """Compute individual SHAP explanation for a 1-row ILPD DataFrame."""
    pipe = pipeline if pipeline is not None else load_selected_pipeline()
    if hasattr(pipe, "named_steps") and "preprocessor" in pipe.named_steps:
        bg = (
            np.asarray(background_transformed)
            if background_transformed is not None
            else np.load(SHAP_BACKGROUND_PATH)
        )
        preprocessor = pipe.named_steps["preprocessor"]
        raw_names = list(preprocessor.get_feature_names_out())
        clean_names = clean_transformed_feature_names(raw_names)
        x = preprocessor.transform(patient_df[FEATURE_COLUMNS])
        explainer = build_exact_ensemble_explainer(pipe, bg)
    else:
        if isinstance(background_transformed, pd.DataFrame):
            raw_background = background_transformed[FEATURE_COLUMNS]
        elif SHAP_RAW_BACKGROUND_PATH.is_file():
            raw_background = pd.read_csv(SHAP_RAW_BACKGROUND_PATH)[FEATURE_COLUMNS]
        else:
            raise FileNotFoundError(
                f"Raw SHAP background is missing: {SHAP_RAW_BACKGROUND_PATH}; "
                "run ml.src.explain after model evaluation."
            )
        clean_names = list(FEATURE_COLUMNS)
        x = patient_df[FEATURE_COLUMNS]
        explainer = build_raw_feature_explainer(pipe, raw_background)
    explanation = explainer(x)

    shap_row = np.asarray(explanation.values[0], dtype=float)
    base_value = float(explanation.base_values[0])

    class_1_idx = list(pipe.classes_).index(1)
    predicted_prob = float(pipe.predict_proba(patient_df[FEATURE_COLUMNS])[0, class_1_idx])
    predicted_binary = int(pipe.predict(patient_df[FEATURE_COLUMNS])[0])
    predicted_selector = 1 if predicted_binary == 1 else 2

    reconstructed_prob = base_value + float(shap_row.sum())
    additivity_error = abs(predicted_prob - reconstructed_prob)

    contributions = aggregate_to_ilpd_features(
        clean_names, shap_row, patient_df.iloc[0]
    )
    positive_contributions = [c for c in contributions if c["shap_value"] > 0]
    negative_contributions = [c for c in contributions if c["shap_value"] < 0]

    return {
        "explainer_method": "ExactExplainer on fitted model pipeline (Selector-1 probability space)",
        "target_class_explained": 1,
        "target_class_label": "Liver Disease Class (Selector 1)",
        "predicted_selector": predicted_selector,
        "predicted_class_1_probability": round(predicted_prob, 6),
        "base_value": round(base_value, 6),
        "additivity_error": float(f"{additivity_error:.2e}"),
        "feature_contributions": contributions,
        "positive_contributions": positive_contributions,
        "negative_contributions": negative_contributions,
        "transformed_feature_names": clean_names,
        "note": (
            "SHAP values show how each input shifted the model's experimental ILPD Selector-1 "
            "probability relative to the training background baseline. Feature attribution does "
            "not prove medical causation."
        ),
    }


def generate_global_shap_artifacts(random_state: int = RANDOM_STATE) -> dict[str, Any]:
    """Generate deterministic background, global SHAP rankings, and summary/bar plots."""
    pipe = load_selected_pipeline()
    selected_metadata = json.loads(SELECTED_MODEL_METADATA_PATH.read_text(encoding="utf-8"))
    clean_df, _ = deduplicate_ilpd(load_raw_ilpd(RAW_ILPD_PATH))
    X_train, X_test, _, _ = split_ilpd_train_test(clean_df, random_state=random_state)

    rng = np.random.default_rng(random_state)
    ARTIFACTS_METADATA_DIR.mkdir(parents=True, exist_ok=True)
    ARTIFACTS_PLOTS_DIR.mkdir(parents=True, exist_ok=True)
    if hasattr(pipe, "named_steps") and "preprocessor" in pipe.named_steps:
        preprocessor = pipe.named_steps["preprocessor"]
        X_train_t = preprocessor.transform(X_train)
        X_test_t = preprocessor.transform(X_test)
        clean_names = clean_transformed_feature_names(list(preprocessor.get_feature_names_out()))
        bg_indices = rng.choice(len(X_train_t), size=min(50, len(X_train_t)), replace=False)
        bg_sample = X_train_t[bg_indices]
        np.save(SHAP_BACKGROUND_PATH, bg_sample)
        explainer = build_exact_ensemble_explainer(pipe, bg_sample)
        explanation = explainer(X_test_t)
        plot_features = X_test_t
        class_1_idx = list(pipe.classes_).index(1)
        probs = pipe.predict_proba(X_test)[:, class_1_idx]
    else:
        bg_indices = rng.choice(len(X_train), size=min(50, len(X_train)), replace=False)
        raw_background = X_train.iloc[bg_indices][FEATURE_COLUMNS].copy()
        raw_background.to_csv(SHAP_RAW_BACKGROUND_PATH, index=False)
        base_pipeline = pipe.named_estimators_["lr"]
        base_preprocessor = base_pipeline.named_steps["preprocessor"]
        np.save(SHAP_BACKGROUND_PATH, base_preprocessor.transform(raw_background))
        clean_names = list(FEATURE_COLUMNS)
        explainer = build_raw_feature_explainer(pipe, raw_background)
        explanation = explainer(X_test[FEATURE_COLUMNS])
        plot_features = None
        class_1_idx = list(pipe.classes_).index(1)
        probs = pipe.predict_proba(X_test[FEATURE_COLUMNS])[:, class_1_idx]

    recon = explanation.base_values + explanation.values.sum(axis=1)
    max_additivity_error = float(np.max(np.abs(probs - recon)))

    # Aggregate transformed SHAP values to the 10 ILPD features for global ranking
    idx_by_name = {name: i for i, name in enumerate(clean_names)}
    global_rows: list[dict[str, Any]] = []
    for col in FEATURE_COLUMNS:
        if col == "Gender" and (
            "Gender_Female" in idx_by_name or "Gender_Male" in idx_by_name
        ):
            col_vals = (
                explanation.values[:, idx_by_name["Gender_Female"]]
                + explanation.values[:, idx_by_name["Gender_Male"]]
            )
        else:
            col_vals = explanation.values[:, idx_by_name[col]]
        mean_abs = float(np.mean(np.abs(col_vals)))
        mean_signed = float(np.mean(col_vals))
        global_rows.append(
            {
                "feature": col,
                "mean_abs_shap": round(mean_abs, 6),
                "mean_signed_shap": round(mean_signed, 6),
            }
        )

    global_rows.sort(key=lambda item: item["mean_abs_shap"], reverse=True)
    for rank, row in enumerate(global_rows, start=1):
        row["rank"] = rank

    # Save SHAP beeswarm summary plot (transformed features)
    plt.figure(figsize=(8.5, 5.5))
    shap.summary_plot(explanation.values, plot_features, feature_names=clean_names, show=False)
    model_key = str(selected_metadata["model_key"])
    plt.title(f"SHAP Summary Plot — {model_key} (Selector 1 Probability)")
    plt.tight_layout()
    plt.savefig(ARTIFACTS_PLOTS_DIR / "shap_summary.png", dpi=150)
    plt.close("all")

    # Save SHAP global mean(|SHAP|) bar plot (10 ILPD features)
    bar_df = pd.DataFrame(global_rows).sort_values("mean_abs_shap", ascending=True)
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.barh(bar_df["feature"], bar_df["mean_abs_shap"], color="#0f766e")
    ax.set_title(f"Global Mean |SHAP| Feature Importance — {model_key}")
    ax.set_xlabel("Mean |SHAP value| (Impact on Selector 1 Probability)")
    plt.tight_layout()
    fig.savefig(ARTIFACTS_PLOTS_DIR / "shap_bar.png", dpi=150)
    plt.close(fig)

    summary = {
        "model_key": model_key,
        "explainer_method": f"ExactExplainer on selected model {model_key} (class-1 probability)",
        "background_samples": int(len(bg_sample)),
        "evaluated_samples": int(len(X_test)),
        "base_value": round(float(np.mean(explanation.base_values)), 6),
        "max_additivity_error": float(f"{max_additivity_error:.2e}"),
        "global_feature_importance": global_rows,
        "transformed_feature_names": clean_names,
    }
    SHAP_GLOBAL_PATH.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


if __name__ == "__main__":
    out = generate_global_shap_artifacts()
    print(json.dumps(out, indent=2))
