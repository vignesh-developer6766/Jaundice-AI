"""Reproducible WHO Global Health Observatory (GHO) public-health data acquisition & ETL.

Downloads real official WHO GHO datasets, preserves raw JSON payloads untouched in
data/public_health/raw/, and produces clean, non-mixed processed CSV/JSON outputs
in data/public_health/processed/ with full provenance, year range, and missingness metadata.
"""

from datetime import datetime, timezone
import json
from pathlib import Path
from typing import Any
import urllib.request

import pandas as pd

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
RAW_PH_DIR = ROOT_DIR / "data" / "public_health" / "raw"
PROCESSED_PH_DIR = ROOT_DIR / "data" / "public_health" / "processed"

GHO_BASE = "https://ghoapi.azureedge.net/api"

WHO_INDICATORS = {
    "SA_0000001457": {
        "filename": "who_gho_SA_0000001457_cirrhosis_2019.json",
        "title": "Liver cirrhosis, age-standardized death rates (15+), per 100,000 population",
        "unit": "deaths per 100,000 population (age-standardized)",
    },
    "SA_0000001457_ARCHIVED": {
        "filename": "who_gho_SA_0000001457_archived_trends.json",
        "title": "Liver cirrhosis, age-standardized death rates (15+), per 100,000 population (archived historical series)",
        "unit": "deaths per 100,000 population (age-standardized)",
    },
    "HEPATITIS_DEATHS_RATE": {
        "filename": "who_gho_HEPATITIS_DEATHS_RATE.json",
        "title": "Hepatitis - Deaths caused by chronic hepatitis B and C (per 100,000 population)",
        "unit": "deaths per 100,000 population",
    },
    "HEPATITIS_HBV_DEATHS_NUM": {
        "filename": "who_gho_HEPATITIS_HBV_DEATHS_NUM.json",
        "title": "Deaths caused by chronic hepatitis B (HBV) infection (number)",
        "unit": "deaths (absolute count)",
    },
}

SEX_LABELS = {
    "SEX_BTSX": "Both Sexes",
    "SEX_MLE": "Male",
    "SEX_FMLE": "Female",
}

AGE_GROUP_LABELS = {
    "AGEGROUP_YEARS15PLUS": "15+ years",
    "AGEGROUP_YEARSALL": "All ages",
}


def _fetch_json(url: str) -> dict[str, Any]:
    with urllib.request.urlopen(url, timeout=45) as resp:
        return json.loads(resp.read().decode("utf-8"))


def download_raw_who_datasets(raw_dir: Path = RAW_PH_DIR) -> dict[str, Path]:
    """Download WHO country dimension values and the 4 selected GHO indicators."""
    raw_dir.mkdir(parents=True, exist_ok=True)
    saved: dict[str, Path] = {}

    countries_path = raw_dir / "who_gho_countries.json"
    countries_payload = _fetch_json(f"{GHO_BASE}/DIMENSION/COUNTRY/DimensionValues")
    countries_path.write_text(json.dumps(countries_payload, indent=2), encoding="utf-8")
    saved["COUNTRY"] = countries_path

    regions_path = raw_dir / "who_gho_regions.json"
    regions_payload = _fetch_json(f"{GHO_BASE}/DIMENSION/REGION/DimensionValues")
    regions_path.write_text(json.dumps(regions_payload, indent=2), encoding="utf-8")
    saved["REGION"] = regions_path

    for code, spec in WHO_INDICATORS.items():
        out_path = raw_dir / spec["filename"]
        payload = _fetch_json(f"{GHO_BASE}/{code}")
        out_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        saved[code] = out_path

    return saved


def _build_spatial_lookup(raw_dir: Path) -> tuple[dict[str, dict[str, str]], dict[str, str]]:
    countries_raw = json.loads((raw_dir / "who_gho_countries.json").read_text(encoding="utf-8"))["value"]
    regions_raw = json.loads((raw_dir / "who_gho_regions.json").read_text(encoding="utf-8"))["value"]

    country_map = {
        row["Code"]: {
            "name": row.get("Title", row["Code"]),
            "region": row.get("ParentTitle") or "Unspecified",
        }
        for row in countries_raw
        if row.get("Code")
    }
    region_map = {
        row["Code"]: row.get("Title", row["Code"])
        for row in regions_raw
        if row.get("Code")
    }
    return country_map, region_map


def process_who_datasets(
    raw_dir: Path = RAW_PH_DIR,
    processed_dir: Path = PROCESSED_PH_DIR,
) -> dict[str, Any]:
    """Clean and transform preserved WHO GHO raw JSON files into separate CSV tables."""
    processed_dir.mkdir(parents=True, exist_ok=True)
    country_map, region_map = _build_spatial_lookup(raw_dir)

    # 1. Cirrhosis 2019 (Country x Sex x AgeGroup)
    cirr_raw = json.loads(
        (raw_dir / WHO_INDICATORS["SA_0000001457"]["filename"]).read_text(encoding="utf-8")
    )["value"]
    cirr_rows = []
    for r in cirr_raw:
        code = r.get("SpatialDim")
        c_info = country_map.get(code, {"name": code, "region": "Unspecified"})
        cirr_rows.append(
            {
                "indicator_code": "SA_0000001457",
                "country_code": code,
                "country_name": c_info["name"],
                "region": c_info["region"],
                "year": r.get("TimeDim"),
                "sex": SEX_LABELS.get(r.get("Dim1"), r.get("Dim1")),
                "age_group": AGE_GROUP_LABELS.get(r.get("Dim2"), r.get("Dim2")),
                "rate_per_100k": r.get("NumericValue"),
            }
        )
    cirr_df = pd.DataFrame(cirr_rows).dropna(subset=["rate_per_100k"])
    cirr_df.to_csv(processed_dir / "cirrhosis_country_sex_age_2019.csv", index=False)

    # 2. Cirrhosis Archived Historical Trends (2000-2012, kept separate from 2019)
    arch_raw = json.loads(
        (raw_dir / WHO_INDICATORS["SA_0000001457_ARCHIVED"]["filename"]).read_text(
            encoding="utf-8"
        )
    )["value"]
    arch_rows = []
    for r in arch_raw:
        code = r.get("SpatialDim")
        c_info = country_map.get(code, {"name": code, "region": "Unspecified"})
        arch_rows.append(
            {
                "indicator_code": "SA_0000001457_ARCHIVED",
                "country_code": code,
                "country_name": c_info["name"],
                "region": c_info["region"],
                "year": r.get("TimeDim"),
                "sex": SEX_LABELS.get(r.get("Dim1"), r.get("Dim1")),
                "rate_per_100k": r.get("NumericValue"),
            }
        )
    arch_df = pd.DataFrame(arch_rows).dropna(subset=["rate_per_100k"])
    arch_df.to_csv(processed_dir / "cirrhosis_historical_trends.csv", index=False)

    # 3. Chronic Hepatitis B & C Mortality Rate (2015-2024)
    hep_raw = json.loads(
        (raw_dir / WHO_INDICATORS["HEPATITIS_DEATHS_RATE"]["filename"]).read_text(
            encoding="utf-8"
        )
    )["value"]
    hep_rows = []
    for r in hep_raw:
        stype = r.get("SpatialDimType")
        scode = r.get("SpatialDim")
        if stype == "COUNTRY":
            sname = country_map.get(scode, {}).get("name", scode)
        elif stype == "REGION":
            sname = region_map.get(scode, scode)
        else:
            sname = "Global" if scode == "GLOBAL" else scode
        hep_rows.append(
            {
                "indicator_code": "HEPATITIS_DEATHS_RATE",
                "spatial_type": stype,
                "spatial_code": scode,
                "spatial_name": sname,
                "year": r.get("TimeDim"),
                "data_nature": r.get("Dim1"),
                "rate_per_100k": r.get("NumericValue"),
            }
        )
    hep_df = pd.DataFrame(hep_rows).dropna(subset=["rate_per_100k"])
    hep_df.to_csv(processed_dir / "hepatitis_mortality_trends.csv", index=False)

    # 4. Chronic Hepatitis B (HBV) Death Counts (2022)
    hbv_raw = json.loads(
        (raw_dir / WHO_INDICATORS["HEPATITIS_HBV_DEATHS_NUM"]["filename"]).read_text(
            encoding="utf-8"
        )
    )["value"]
    hbv_rows = []
    for r in hbv_raw:
        code = r.get("SpatialDim")
        c_info = country_map.get(code, {"name": code, "region": "Unspecified"})
        hbv_rows.append(
            {
                "indicator_code": "HEPATITIS_HBV_DEATHS_NUM",
                "country_code": code,
                "country_name": c_info["name"],
                "region": c_info["region"],
                "year": r.get("TimeDim"),
                "deaths": r.get("NumericValue"),
            }
        )
    hbv_df = pd.DataFrame(hbv_rows).dropna(subset=["deaths"])
    hbv_df.to_csv(processed_dir / "hbv_deaths_by_country_2022.csv", index=False)

    metadata = {
        "source": "World Health Organization — Global Health Observatory (GHO) OData API",
        "api_base_url": GHO_BASE,
        "license_and_terms": (
            "WHO Open Data / CC BY 4.0 IGO (non-commercial research & educational attribution; "
            "see https://www.who.int/about/policies/publishing/data-policy)"
        ),
        "processed_at_utc": datetime.now(timezone.utc).isoformat(),
        "datasets": {
            "cirrhosis_2019": {
                "indicator_code": "SA_0000001457",
                "title": WHO_INDICATORS["SA_0000001457"]["title"],
                "unit": WHO_INDICATORS["SA_0000001457"]["unit"],
                "raw_rows": len(cirr_raw),
                "clean_rows": int(len(cirr_df)),
                "missing_numeric_values": int(len(cirr_raw) - len(cirr_df)),
                "countries": int(cirr_df["country_code"].nunique()),
                "years": sorted(int(y) for y in cirr_df["year"].unique()),
                "sex_categories": sorted(cirr_df["sex"].unique().tolist()),
                "age_groups": sorted(cirr_df["age_group"].unique().tolist()),
            },
            "cirrhosis_historical_archive": {
                "indicator_code": "SA_0000001457_ARCHIVED",
                "title": WHO_INDICATORS["SA_0000001457_ARCHIVED"]["title"],
                "unit": WHO_INDICATORS["SA_0000001457_ARCHIVED"]["unit"],
                "raw_rows": len(arch_raw),
                "clean_rows": int(len(arch_df)),
                "missing_numeric_values": int(len(arch_raw) - len(arch_df)),
                "countries": int(arch_df["country_code"].nunique()),
                "years": sorted(int(y) for y in arch_df["year"].unique()),
                "sex_categories": sorted(arch_df["sex"].unique().tolist()),
            },
            "hepatitis_mortality_trends": {
                "indicator_code": "HEPATITIS_DEATHS_RATE",
                "title": WHO_INDICATORS["HEPATITIS_DEATHS_RATE"]["title"],
                "unit": WHO_INDICATORS["HEPATITIS_DEATHS_RATE"]["unit"],
                "raw_rows": len(hep_raw),
                "clean_rows": int(len(hep_df)),
                "missing_numeric_values": int(len(hep_raw) - len(hep_df)),
                "years": sorted(int(y) for y in hep_df["year"].unique()),
                "spatial_types": sorted(hep_df["spatial_type"].unique().tolist()),
            },
            "hbv_deaths_2022": {
                "indicator_code": "HEPATITIS_HBV_DEATHS_NUM",
                "title": WHO_INDICATORS["HEPATITIS_HBV_DEATHS_NUM"]["title"],
                "unit": WHO_INDICATORS["HEPATITIS_HBV_DEATHS_NUM"]["unit"],
                "raw_rows": len(hbv_raw),
                "clean_rows": int(len(hbv_df)),
                "missing_numeric_values": int(len(hbv_raw) - len(hbv_df)),
                "countries": int(hbv_df["country_code"].nunique()),
                "years": sorted(int(y) for y in hbv_df["year"].unique()),
            },
        },
        "unavailable_indicators": [
            "Granular 5-year age brackets (only '15+ years' and 'All ages' are published in SA_0000001457)",
            "Cirrhosis absolute death counts & population denominators (not published in SA_0000001457)",
            "Non-viral jaundice incidence / total disease cases globally (not published in selected WHO GHO endpoints)",
        ],
    }

    (processed_dir / "public_health_metadata.json").write_text(
        json.dumps(metadata, indent=2), encoding="utf-8"
    )
    return metadata


if __name__ == "__main__":
    download_raw_who_datasets()
    meta = process_who_datasets()
    print(json.dumps(meta, indent=2))
