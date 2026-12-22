"""Automated Phase 9 public-health mortality dataset acquisition & ETL tests."""

import json

import pandas as pd

from ml.src.public_health_etl import PROCESSED_PH_DIR, RAW_PH_DIR, WHO_INDICATORS


def test_raw_who_gho_files_preserved():
    assert (RAW_PH_DIR / "who_gho_countries.json").is_file()
    assert (RAW_PH_DIR / "who_gho_regions.json").is_file()
    for spec in WHO_INDICATORS.values():
        raw_file = RAW_PH_DIR / spec["filename"]
        assert raw_file.is_file()
        payload = json.loads(raw_file.read_text(encoding="utf-8"))
        assert "value" in payload and len(payload["value"]) > 0


def test_processed_who_gho_tables_and_metadata():
    meta_path = PROCESSED_PH_DIR / "public_health_metadata.json"
    assert meta_path.is_file()
    meta = json.loads(meta_path.read_text(encoding="utf-8"))

    assert "World Health Organization" in meta["source"]
    assert "CC BY 4.0" in meta["license_and_terms"]
    assert len(meta["unavailable_indicators"]) >= 3

    cirr = pd.read_csv(PROCESSED_PH_DIR / "cirrhosis_country_sex_age_2019.csv")
    assert len(cirr) == 1080
    assert cirr["country_code"].nunique() == 180
    assert set(cirr["sex"].unique()) == {"Both Sexes", "Female", "Male"}
    assert set(cirr["age_group"].unique()) == {"15+ years", "All ages"}
    assert cirr["rate_per_100k"].isnull().sum() == 0

    arch = pd.read_csv(PROCESSED_PH_DIR / "cirrhosis_historical_trends.csv")
    assert len(arch) == 1071
    assert meta["datasets"]["cirrhosis_historical_archive"]["missing_numeric_values"] == 35
    assert set(arch["indicator_code"].unique()) == {"SA_0000001457_ARCHIVED"}

    hep = pd.read_csv(PROCESSED_PH_DIR / "hepatitis_mortality_trends.csv")
    assert len(hep) == 252
    assert set(hep["year"].unique()) == set(range(2015, 2025))
    assert set(hep["indicator_code"].unique()) == {"HEPATITIS_DEATHS_RATE"}

    hbv = pd.read_csv(PROCESSED_PH_DIR / "hbv_deaths_by_country_2022.csv")
    assert len(hbv) == 159
    assert set(hbv["indicator_code"].unique()) == {"HEPATITIS_HBV_DEATHS_NUM"}
