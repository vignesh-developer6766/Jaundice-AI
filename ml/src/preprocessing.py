"""Reproducible ILPD dataset loading, cleaning, splitting, and SMOTE preprocessing.

All transformers and SMOTE resampling are composed inside an imbalanced-learn
Pipeline so parameters and synthetic samples are computed strictly from training
folds—never from validation or held-out test records.
"""

from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from imblearn.over_sampling import SMOTE
from imblearn.pipeline import Pipeline as ImbPipeline
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline as SklearnPipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

FEATURE_COLUMNS: list[str] = [
    "Age",
    "Gender",
    "TB",
    "DB",
    "Alkphos",
    "Sgpt",
    "Sgot",
    "TP",
    "ALB",
    "A/G Ratio",
]
NUMERIC_FEATURES: list[str] = [
    "Age",
    "TB",
    "DB",
    "Alkphos",
    "Sgpt",
    "Sgot",
    "TP",
    "ALB",
    "A/G Ratio",
]
CATEGORICAL_FEATURES: list[str] = ["Gender"]
TARGET_COLUMN = "Selector"
RANDOM_STATE = 42

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
RAW_ILPD_PATH = ROOT_DIR / "data" / "raw" / "ilpd.csv"


def fetch_and_save_ilpd(output_path: Path = RAW_ILPD_PATH) -> pd.DataFrame:
    """Download UCI ILPD (ID 225) via ucimlrepo and preserve it as raw CSV."""
    from ucimlrepo import fetch_ucirepo

    ilpd = fetch_ucirepo(id=225)
    df = pd.concat([ilpd.data.features, ilpd.data.targets], axis=1)
    expected = FEATURE_COLUMNS + [TARGET_COLUMN]
    if list(df.columns) != expected:
        raise ValueError(f"Unexpected ILPD columns: {list(df.columns)}")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(output_path, index=False)
    return df


def load_raw_ilpd(csv_path: Path = RAW_ILPD_PATH) -> pd.DataFrame:
    """Load preserved raw ILPD CSV and verify exact schema."""
    if not csv_path.is_file():
        raise FileNotFoundError(f"Raw ILPD dataset not found at {csv_path}")
    df = pd.read_csv(csv_path)
    expected = FEATURE_COLUMNS + [TARGET_COLUMN]
    if list(df.columns) != expected:
        raise ValueError(f"Expected columns {expected}, got {list(df.columns)}")
    return df


def deduplicate_ilpd(df: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Remove exact duplicate rows and return clean DataFrame plus audit summary."""
    raw_rows = int(len(df))
    duplicates_removed = int(df.duplicated().sum())
    dedup_df = df.drop_duplicates().reset_index(drop=True)
    summary = {
        "raw_rows": raw_rows,
        "duplicates_removed": duplicates_removed,
        "deduplicated_rows": int(len(dedup_df)),
        "missing_values": {col: int(cnt) for col, cnt in dedup_df.isnull().sum().items()},
        "selector_counts": {
            int(k): int(v) for k, v in dedup_df[TARGET_COLUMN].value_counts().sort_index().items()
        },
    }
    return dedup_df, summary


def encode_binary_target(y: pd.Series) -> pd.Series:
    """Map ILPD Selector (1=Liver Patient, 2=Non-Liver Patient) to binary (1, 0)."""
    invalid = set(y.unique()) - {1, 2}
    if invalid:
        raise ValueError(f"Unexpected target labels: {invalid}")
    return (y == 1).astype(int)


def decode_binary_target(y_binary: np.ndarray | pd.Series) -> np.ndarray:
    """Map binary prediction (1, 0) back to ILPD Selector (1, 2)."""
    arr = np.asarray(y_binary)
    return np.where(arr == 1, 1, 2)


def split_ilpd_train_test(
    df: pd.DataFrame,
    test_size: float = 0.2,
    random_state: int = RANDOM_STATE,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.Series, pd.Series]:
    """Perform stratified 80/20 train/test split on deduplicated ILPD features and Selector target."""
    X = df[FEATURE_COLUMNS].copy()
    y = df[TARGET_COLUMN].copy()
    return train_test_split(
        X,
        y,
        test_size=test_size,
        random_state=random_state,
        stratify=y,
    )


def build_preprocessor() -> ColumnTransformer:
    """Build unfitted ColumnTransformer for ILPD numeric and Gender features."""
    numeric_pipeline = SklearnPipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
        ]
    )
    categorical_pipeline = SklearnPipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="most_frequent")),
            ("encoder", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
        ]
    )
    return ColumnTransformer(
        transformers=[
            ("num", numeric_pipeline, NUMERIC_FEATURES),
            ("cat", categorical_pipeline, CATEGORICAL_FEATURES),
        ]
    )


def build_training_pipeline(
    estimator: Any,
    use_smote: bool = True,
    random_state: int = RANDOM_STATE,
) -> ImbPipeline:
    """Wrap preprocessing, optional training-only SMOTE, and estimator in one Pipeline.

    Because imbalanced-learn Pipeline executes SMOTE only during fit() / CV training
    folds, held-out validation and test sets are never resampled.
    """
    steps: list[tuple[str, Any]] = [("preprocessor", build_preprocessor())]
    if use_smote:
        steps.append(("smote", SMOTE(random_state=random_state)))
    steps.append(("classifier", estimator))
    return ImbPipeline(steps=steps)


def summarize_iqr_outliers(df: pd.DataFrame) -> dict[str, dict[str, float]]:
    """Compute IQR outlier bounds and counts for numerical ILPD features (read-only EDA)."""
    report: dict[str, dict[str, float]] = {}
    for col in NUMERIC_FEATURES:
        series = df[col].dropna()
        q1 = float(series.quantile(0.25))
        q3 = float(series.quantile(0.75))
        iqr = q3 - q1
        lower = q1 - 1.5 * iqr
        upper = q3 + 1.5 * iqr
        outlier_count = int(((series < lower) | (series > upper)).sum())
        report[col] = {
            "q1": round(q1, 4),
            "median": round(float(series.median()), 4),
            "q3": round(q3, 4),
            "iqr": round(iqr, 4),
            "outlier_count": outlier_count,
        }
    return report


if __name__ == "__main__":
    raw_df = fetch_and_save_ilpd()
    clean_df, stats = deduplicate_ilpd(raw_df)
    print("Saved raw ILPD CSV to:", RAW_ILPD_PATH)
    print("Summary:", stats)
