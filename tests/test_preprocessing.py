"""Automated Phase 2 data, preprocessing, and SMOTE leakage-prevention tests."""

import numpy as np
import pandas as pd
from sklearn.dummy import DummyClassifier

from ml.src.preprocessing import (
    FEATURE_COLUMNS,
    RAW_ILPD_PATH,
    build_preprocessor,
    build_training_pipeline,
    decode_binary_target,
    deduplicate_ilpd,
    encode_binary_target,
    load_raw_ilpd,
    split_ilpd_train_test,
    summarize_iqr_outliers,
)


def test_raw_ilpd_dataset_shape_and_columns():
    df = load_raw_ilpd(RAW_ILPD_PATH)
    assert df.shape == (583, 11)
    assert list(df.columns) == FEATURE_COLUMNS + ["Selector"]
    assert int(df["A/G Ratio"].isnull().sum()) == 4


def test_deduplicate_ilpd_removes_13_exact_duplicates():
    df = load_raw_ilpd(RAW_ILPD_PATH)
    dedup_df, summary = deduplicate_ilpd(df)
    assert summary["raw_rows"] == 583
    assert summary["duplicates_removed"] == 13
    assert summary["deduplicated_rows"] == 570
    assert dedup_df.shape == (570, 11)
    assert summary["selector_counts"] == {1: 406, 2: 164}
    assert summary["missing_values"]["A/G Ratio"] == 4


def test_stratified_split_preserves_proportions_and_disjoint_indices():
    dedup_df, _ = deduplicate_ilpd(load_raw_ilpd(RAW_ILPD_PATH))
    X_train, X_test, y_train, y_test = split_ilpd_train_test(dedup_df)

    assert X_train.shape == (456, 10)
    assert X_test.shape == (114, 10)
    assert len(set(X_train.index).intersection(set(X_test.index))) == 0
    assert y_train.value_counts().to_dict() == {1: 325, 2: 131}
    assert y_test.value_counts().to_dict() == {1: 81, 2: 33}


def test_target_encoding_roundtrip():
    y = pd.Series([1, 2, 1, 2])
    y_bin = encode_binary_target(y)
    assert list(y_bin) == [1, 0, 1, 0]
    assert list(decode_binary_target(y_bin)) == [1, 2, 1, 2]


def test_preprocessor_fits_on_train_only_and_handles_missing_ag_ratio():
    dedup_df, _ = deduplicate_ilpd(load_raw_ilpd(RAW_ILPD_PATH))
    X_train, X_test, _, _ = split_ilpd_train_test(dedup_df)

    preprocessor = build_preprocessor()
    X_train_t = preprocessor.fit_transform(X_train)
    X_test_t = preprocessor.transform(X_test)

    # 9 numeric + 2 one-hot Gender columns = 11 transformed features
    assert X_train_t.shape == (456, 11)
    assert X_test_t.shape == (114, 11)
    assert not np.isnan(X_train_t).any()
    assert not np.isnan(X_test_t).any()

    # Verify imputer learned median from X_train only (not X_train + X_test)
    expected_train_median = float(X_train["A/G Ratio"].median())
    learned_medians = preprocessor.named_transformers_["num"].named_steps["imputer"].statistics_
    assert np.isclose(learned_medians[-1], expected_train_median)


def test_smote_pipeline_resamples_only_training_data_never_test_data():
    dedup_df, _ = deduplicate_ilpd(load_raw_ilpd(RAW_ILPD_PATH))
    X_train, X_test, y_train, y_test = split_ilpd_train_test(dedup_df)
    y_train_bin = encode_binary_target(y_train)
    y_test_bin = encode_binary_target(y_test)

    pipe = build_training_pipeline(DummyClassifier(strategy="most_frequent"), use_smote=True)
    pipe.fit(X_train, y_train_bin)

    # Verify test predictions shape matches untouched X_test (114)
    preds = pipe.predict(X_test)
    assert preds.shape == (114,)
    assert len(y_test_bin) == 114

    # Verify SMOTE inside pipeline balanced training classes (325 each)
    X_tr_prep = pipe.named_steps["preprocessor"].transform(X_train)
    _, y_res = pipe.named_steps["smote"].fit_resample(X_tr_prep, y_train_bin)
    unique, counts = np.unique(y_res, return_counts=True)
    assert dict(zip(unique.tolist(), counts.tolist())) == {0: 325, 1: 325}


def test_iqr_outlier_summary_covers_all_9_numeric_features():
    dedup_df, _ = deduplicate_ilpd(load_raw_ilpd(RAW_ILPD_PATH))
    outliers = summarize_iqr_outliers(dedup_df)
    assert len(outliers) == 9
    for stats in outliers.values():
        assert stats["outlier_count"] >= 0
