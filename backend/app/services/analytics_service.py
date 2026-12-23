"""Service layer for Module C Global Public-Health Mortality Analytics (Phase 10).

Reads processed WHO Global Health Observatory (GHO) CSV tables and metadata from
``data/public_health/processed/``. Keeps every WHO indicator strictly separate and
never fabricates missing statistics or clinical claims.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
import json
from pathlib import Path
from typing import Literal

import pandas as pd

from backend.app.core.config import AppSettings
from backend.app.schemas.analytics_schema import (
    AgeGroupAggregate,
    AgeGroupsResponse,
    AnalyticsDatasetInfo,
    AnalyticsOverviewResponse,
    CountryAnalyticsResponse,
    CountryCirrhosisRecord,
    CountryComparisonResponse,
    CountryComparisonRow,
    GenderAggregate,
    GenderAnalyticsResponse,
    MortalityRecord,
    MortalityResponse,
    MortalityTrendsResponse,
    TrendPoint,
)

SOURCE_ATTRIBUTION = "World Health Organization — Global Health Observatory (GHO)"

ANALYTICS_DISCLAIMER = (
    "For educational and public-health research purposes only. These WHO GHO indicators "
    "describe population-level liver cirrhosis and viral hepatitis mortality trends, not "
    "individual patient prognosis or clinical diagnoses."
)

REQUIRED_FILES = (
    "public_health_metadata.json",
    "cirrhosis_country_sex_age_2019.csv",
    "cirrhosis_historical_trends.csv",
    "hepatitis_mortality_trends.csv",
    "hbv_deaths_by_country_2022.csv",
)


class AnalyticsDataUnavailableError(RuntimeError):
    """Raised when processed public-health datasets cannot be loaded."""


class AnalyticsValidationError(ValueError):
    """Raised when analytics query parameters are invalid."""


class AnalyticsNotFoundError(LookupError):
    """Raised when no public-health records match the requested identifiers."""


@dataclass(frozen=True)
class LoadedPublicHealthData:
    """In-memory snapshot of processed WHO GHO datasets and metadata."""

    metadata: dict
    cirrhosis_2019: pd.DataFrame
    cirrhosis_archive: pd.DataFrame
    hepatitis_trends: pd.DataFrame
    hbv_2022: pd.DataFrame


@lru_cache(maxsize=4)
def _load_cached_data(resolved_dir: str) -> LoadedPublicHealthData:
    base = Path(resolved_dir)
    if not base.is_dir():
        raise AnalyticsDataUnavailableError("Public-health analytics directory is unavailable.")

    for filename in REQUIRED_FILES:
        if not (base / filename).is_file():
            raise AnalyticsDataUnavailableError(
                f"Required public-health dataset '{filename}' is missing."
            )

    try:
        metadata = json.loads((base / "public_health_metadata.json").read_text(encoding="utf-8"))
        cirrhosis_2019 = pd.read_csv(base / "cirrhosis_country_sex_age_2019.csv")
        cirrhosis_archive = pd.read_csv(base / "cirrhosis_historical_trends.csv")
        hepatitis_trends = pd.read_csv(base / "hepatitis_mortality_trends.csv")
        hbv_2022 = pd.read_csv(base / "hbv_deaths_by_country_2022.csv")
    except Exception as exc:
        raise AnalyticsDataUnavailableError("Failed to read public-health analytics datasets.") from exc

    return LoadedPublicHealthData(
        metadata=metadata,
        cirrhosis_2019=cirrhosis_2019,
        cirrhosis_archive=cirrhosis_archive,
        hepatitis_trends=hepatitis_trends,
        hbv_2022=hbv_2022,
    )


class PublicHealthAnalyticsService:
    """Query interface over processed WHO GHO mortality tables."""

    def __init__(self, processed_dir: Path | None = None) -> None:
        self.processed_dir = (
            processed_dir if processed_dir is not None else AppSettings().public_health_processed_dir
        )

    def _data(self) -> LoadedPublicHealthData:
        return _load_cached_data(str(self.processed_dir.resolve()))

    def data_status(self) -> dict[str, object]:
        """Lightweight availability probe for health checks without crashing startup."""
        try:
            data = self._data()
            return {
                "available": True,
                "source": data.metadata.get("source", SOURCE_ATTRIBUTION),
                "processed_at_utc": data.metadata.get("processed_at_utc"),
            }
        except AnalyticsDataUnavailableError:
            return {"available": False, "source": None, "processed_at_utc": None}

    def get_overview(self) -> AnalyticsOverviewResponse:
        """Return dataset inventory, key verified summary figures, and unavailable indicators."""
        data = self._data()
        meta = data.metadata

        dataset_items: list[AnalyticsDatasetInfo] = []
        for key, item in meta.get("datasets", {}).items():
            dataset_items.append(
                AnalyticsDatasetInfo(
                    key=key,
                    indicator_code=item["indicator_code"],
                    title=item["title"],
                    unit=item["unit"],
                    clean_rows=int(item["clean_rows"]),
                    missing_numeric_values=int(item["missing_numeric_values"]),
                    years=[int(y) for y in item["years"]],
                    countries=int(item["countries"]) if "countries" in item else None,
                )
            )

        c19_base = data.cirrhosis_2019[
            (data.cirrhosis_2019["sex"] == "Both Sexes")
            & (data.cirrhosis_2019["age_group"] == "All ages")
        ]
        if c19_base.empty:
            raise AnalyticsDataUnavailableError("Cirrhosis 2019 baseline slice is empty.")

        max_row = c19_base.loc[c19_base["rate_per_100k"].idxmax()]
        min_row = c19_base.loc[c19_base["rate_per_100k"].idxmin()]

        global_hep = data.hepatitis_trends[data.hepatitis_trends["spatial_type"] == "GLOBAL"]
        if global_hep.empty:
            raise AnalyticsDataUnavailableError("Global hepatitis trend slice is empty.")
        latest_hep = global_hep.sort_values("year").iloc[-1]

        return AnalyticsOverviewResponse(
            source=meta.get("source", SOURCE_ATTRIBUTION),
            api_base_url=meta.get("api_base_url", "https://ghoapi.azureedge.net/api"),
            license_and_terms=meta.get("license_and_terms", "WHO Open Data / CC BY 4.0 IGO"),
            processed_at_utc=meta.get("processed_at_utc", ""),
            datasets=dataset_items,
            total_cirrhosis_countries_2019=int(data.cirrhosis_2019["country_code"].nunique()),
            cirrhosis_global_mean_both_sexes_all_ages_2019=round(
                float(c19_base["rate_per_100k"].mean()), 2
            ),
            highest_cirrhosis_country_2019={
                "country_code": str(max_row["country_code"]),
                "country_name": str(max_row["country_name"]),
                "region": str(max_row["region"]),
                "rate_per_100k": round(float(max_row["rate_per_100k"]), 2),
            },
            lowest_cirrhosis_country_2019={
                "country_code": str(min_row["country_code"]),
                "country_name": str(min_row["country_name"]),
                "region": str(min_row["region"]),
                "rate_per_100k": round(float(min_row["rate_per_100k"]), 2),
            },
            latest_global_hepatitis_rate_per_100k={
                "year": int(latest_hep["year"]),
                "rate_per_100k": round(float(latest_hep["rate_per_100k"]), 2),
            },
            total_hbv_deaths_2022_across_reporting_countries=round(
                float(data.hbv_2022["deaths"].sum()), 1
            ),
            unavailable_indicators=list(meta.get("unavailable_indicators", [])),
            disclaimer=ANALYTICS_DISCLAIMER,
        )

    def get_countries(
        self,
        *,
        region: str | None = None,
        sex: str = "Both Sexes",
        age_group: str = "All ages",
        search: str | None = None,
        sort_by: Literal["rate", "hbv_deaths", "country_name"] = "rate",
        sort_order: Literal["asc", "desc"] = "desc",
        limit: int = 50,
    ) -> CountryAnalyticsResponse:
        """Return filtered 2019 country-level cirrhosis rates alongside optional 2022 HBV deaths."""
        data = self._data()
        df = data.cirrhosis_2019.copy()
        available_regions = sorted(df["region"].dropna().unique().tolist())

        valid_sexes = {"Both Sexes", "Female", "Male"}
        if sex not in valid_sexes:
            raise AnalyticsValidationError(
                f"Invalid sex '{sex}'. Expected one of {sorted(valid_sexes)}."
            )
        valid_ages = {"All ages", "15+ years"}
        if age_group not in valid_ages:
            raise AnalyticsValidationError(
                f"Invalid age_group '{age_group}'. Expected one of {sorted(valid_ages)}."
            )
        if region and region not in available_regions:
            raise AnalyticsValidationError(
                f"Unknown WHO region '{region}'. Expected one of {available_regions}."
            )

        filtered = df[(df["sex"] == sex) & (df["age_group"] == age_group)].copy()
        if region:
            filtered = filtered[filtered["region"] == region]
        if search and search.strip():
            needle = search.strip().lower()
            filtered = filtered[
                filtered["country_name"].str.lower().str.contains(needle, regex=False)
                | filtered["country_code"].str.lower().str.contains(needle, regex=False)
            ]

        hbv_lookup = data.hbv_2022.set_index("country_code")["deaths"].to_dict()
        filtered["hbv_deaths_2022"] = filtered["country_code"].map(hbv_lookup)

        ascending = sort_order == "asc"
        if sort_by == "rate":
            filtered = filtered.sort_values(
                by=["rate_per_100k", "country_name"], ascending=[ascending, True]
            )
        elif sort_by == "hbv_deaths":
            filtered = filtered.sort_values(
                by=["hbv_deaths_2022", "country_name"],
                ascending=[ascending, True],
                na_position="last",
            )
        else:
            filtered = filtered.sort_values(by="country_name", ascending=ascending)

        total_matching = int(len(filtered))
        limited = filtered.head(limit)

        records = [
            CountryCirrhosisRecord(
                country_code=str(row["country_code"]),
                country_name=str(row["country_name"]),
                region=str(row["region"]),
                year=int(row["year"]),
                sex=str(row["sex"]),
                age_group=str(row["age_group"]),
                cirrhosis_rate_per_100k=round(float(row["rate_per_100k"]), 2),
                hbv_deaths_2022=(
                    round(float(row["hbv_deaths_2022"]), 1)
                    if pd.notna(row["hbv_deaths_2022"])
                    else None
                ),
            )
            for _, row in limited.iterrows()
        ]

        c19_meta = data.metadata["datasets"]["cirrhosis_2019"]
        return CountryAnalyticsResponse(
            indicator_code=c19_meta["indicator_code"],
            indicator_title=c19_meta["title"],
            unit=c19_meta["unit"],
            source=SOURCE_ATTRIBUTION,
            total_matching=total_matching,
            available_regions=available_regions,
            records=records,
        )

    def get_mortality_trends(
        self,
        *,
        indicator: Literal["hepatitis", "cirrhosis_archive"] = "hepatitis",
        spatial_type: Literal["GLOBAL", "REGION", "COUNTRY", "ALL"] = "GLOBAL",
        spatial_code: str | None = None,
        region: str | None = None,
        sex: str = "Both Sexes",
        start_year: int | None = None,
        end_year: int | None = None,
    ) -> MortalityTrendsResponse:
        """Return year-wise trends for WHO Hepatitis (2015-2024) or archived Cirrhosis (2000-2012)."""
        if start_year is not None and end_year is not None and start_year > end_year:
            raise AnalyticsValidationError("start_year must be less than or equal to end_year.")

        data = self._data()

        if indicator == "hepatitis":
            return self._hepatitis_trends(
                data=data,
                spatial_type=spatial_type,
                spatial_code=spatial_code,
                start_year=start_year,
                end_year=end_year,
            )

        if indicator == "cirrhosis_archive":
            return self._cirrhosis_archive_trends(
                data=data,
                spatial_code=spatial_code,
                region=region,
                sex=sex,
                start_year=start_year,
                end_year=end_year,
            )

        raise AnalyticsValidationError(
            f"Unsupported indicator '{indicator}'. Expected 'hepatitis' or 'cirrhosis_archive'."
        )

    def get_mortality_records(
        self,
        *,
        country: str | None = None,
        year: int,
        age_group: str = "All ages",
        sex: str = "Both Sexes",
    ) -> MortalityResponse:
        """Return distinct source observations without combining incompatible indicators."""
        data = self._data()
        if sex not in {"Both Sexes", "Male", "Female"}:
            raise AnalyticsValidationError("sex must be Both Sexes, Male, or Female.")
        if age_group not in {"All ages", "15+ years"}:
            raise AnalyticsValidationError("age_group must be All ages or 15+ years.")
        country_code = country.upper() if country else None
        if country_code and (len(country_code) != 3 or not country_code.isalpha()):
            raise AnalyticsValidationError("country must be a three-letter ISO-3 code.")

        records: list[MortalityRecord] = []
        unavailable: list[str] = []
        c19_meta = data.metadata["datasets"]["cirrhosis_2019"]
        archive_meta = data.metadata["datasets"]["cirrhosis_historical_archive"]
        hepatitis_meta = data.metadata["datasets"]["hepatitis_mortality_trends"]
        hbv_meta = data.metadata["datasets"]["hbv_deaths_2022"]

        if year == 2019:
            subset = data.cirrhosis_2019[
                (data.cirrhosis_2019["year"] == year)
                & (data.cirrhosis_2019["sex"] == sex)
                & (data.cirrhosis_2019["age_group"] == age_group)
            ]
            if country_code:
                subset = subset[subset["country_code"] == country_code]
            records.extend(
                MortalityRecord(
                    indicator_code=c19_meta["indicator_code"],
                    indicator_title=c19_meta["title"],
                    country_code=str(row["country_code"]),
                    country_name=str(row["country_name"]),
                    region=str(row["region"]),
                    year=year,
                    sex=sex,
                    age_group=age_group,
                    value=float(row["rate_per_100k"]),
                    unit=c19_meta["unit"],
                )
                for _, row in subset.iterrows()
            )
        elif year in set(archive_meta["years"]):
            subset = data.cirrhosis_archive[
                (data.cirrhosis_archive["year"] == year)
                & (data.cirrhosis_archive["sex"] == sex)
            ]
            if country_code:
                subset = subset[subset["country_code"] == country_code]
            records.extend(
                MortalityRecord(
                    indicator_code=archive_meta["indicator_code"],
                    indicator_title=archive_meta["title"],
                    country_code=str(row["country_code"]),
                    country_name=str(row["country_name"]),
                    region=str(row["region"]),
                    year=year,
                    sex=sex,
                    value=float(row["rate_per_100k"]),
                    unit=archive_meta["unit"],
                )
                for _, row in subset.iterrows()
                if pd.notna(row["rate_per_100k"])
            )
            unavailable.append(
                "The archived cirrhosis series does not publish age-group breakdowns."
            )
        elif year not in hepatitis_meta["years"]:
            unavailable.append(f"No selected WHO mortality dataset covers year {year}.")

        if year in hepatitis_meta["years"]:
            if sex == "Both Sexes" and age_group == "All ages":
                subset = data.hepatitis_trends[
                    (data.hepatitis_trends["year"] == year)
                    & (data.hepatitis_trends["spatial_type"] == "COUNTRY")
                ]
                if country_code:
                    subset = subset[subset["spatial_code"] == country_code]
                records.extend(
                    MortalityRecord(
                        indicator_code=hepatitis_meta["indicator_code"],
                        indicator_title=hepatitis_meta["title"],
                        country_code=str(row["spatial_code"]),
                        country_name=str(row["spatial_name"]),
                        region="",
                        year=year,
                        value=float(row["rate_per_100k"]),
                        unit=hepatitis_meta["unit"],
                    )
                    for _, row in subset.iterrows()
                )
            else:
                unavailable.append(
                    "The hepatitis mortality-rate indicator is not stratified by sex or age group."
                )

        if year == 2022:
            if sex == "Both Sexes" and age_group == "All ages":
                subset = data.hbv_2022.copy()
                if country_code:
                    subset = subset[subset["country_code"] == country_code]
                records.extend(
                    MortalityRecord(
                        indicator_code=hbv_meta["indicator_code"],
                        indicator_title=hbv_meta["title"],
                        country_code=str(row["country_code"]),
                        country_name=str(row["country_name"]),
                        region=str(row["region"]),
                        year=year,
                        value=float(row["deaths"]),
                        unit=hbv_meta["unit"],
                    )
                    for _, row in subset.iterrows()
                )
            else:
                unavailable.append(
                    "Absolute HBV death counts are not stratified by sex or age group."
                )

        if country_code and records and not any(
            item.country_code == country_code for item in records
        ):
            raise AnalyticsNotFoundError(f"No mortality observations found for country '{country_code}'.")
        records.sort(key=lambda item: (item.country_code, item.indicator_code))
        return MortalityResponse(
            source=data.metadata.get("source", SOURCE_ATTRIBUTION),
            requested_filters={
                "country": country_code,
                "year": year,
                "age_group": age_group,
                "sex": sex,
            },
            available_indicators=sorted({item.indicator_code for item in records}),
            unavailable_note=" ".join(unavailable),
            records=records,
        )

    def _hepatitis_trends(
        self,
        *,
        data: LoadedPublicHealthData,
        spatial_type: Literal["GLOBAL", "REGION", "COUNTRY", "ALL"],
        spatial_code: str | None,
        start_year: int | None,
        end_year: int | None,
    ) -> MortalityTrendsResponse:
        df = data.hepatitis_trends.copy()
        codes_df = (
            df[["spatial_type", "spatial_code", "spatial_name"]]
            .drop_duplicates()
            .sort_values(["spatial_type", "spatial_name"])
        )
        available_codes = [
            {
                "spatial_type": str(r["spatial_type"]),
                "spatial_code": str(r["spatial_code"]),
                "spatial_name": str(r["spatial_name"]),
            }
            for _, r in codes_df.iterrows()
        ]

        if spatial_code:
            norm_code = spatial_code.strip().upper()
            df = df[df["spatial_code"].str.upper() == norm_code]
            if df.empty:
                raise AnalyticsNotFoundError(
                    f"No hepatitis trend records found for spatial_code '{spatial_code}'."
                )
        elif spatial_type != "ALL":
            df = df[df["spatial_type"] == spatial_type]

        if start_year is not None:
            df = df[df["year"] >= start_year]
        if end_year is not None:
            df = df[df["year"] <= end_year]

        df = df.sort_values(["spatial_type", "spatial_name", "year"])
        series = [
            TrendPoint(
                spatial_type=str(r["spatial_type"]),
                spatial_code=str(r["spatial_code"]),
                spatial_name=str(r["spatial_name"]),
                year=int(r["year"]),
                rate_per_100k=round(float(r["rate_per_100k"]), 2),
                data_nature=str(r["data_nature"]),
            )
            for _, r in df.iterrows()
        ]

        hep_meta = data.metadata["datasets"]["hepatitis_mortality_trends"]
        years = sorted(df["year"].unique().tolist()) if not df.empty else list(hep_meta["years"])
        return MortalityTrendsResponse(
            indicator_code=hep_meta["indicator_code"],
            indicator_title=hep_meta["title"],
            unit=hep_meta["unit"],
            source=SOURCE_ATTRIBUTION,
            year_range=[int(min(years)), int(max(years))],
            available_spatial_codes=available_codes,
            series=series,
        )

    def _cirrhosis_archive_trends(
        self,
        *,
        data: LoadedPublicHealthData,
        spatial_code: str | None,
        region: str | None,
        sex: str,
        start_year: int | None,
        end_year: int | None,
    ) -> MortalityTrendsResponse:
        valid_sexes = {"Both Sexes", "Female", "Male"}
        if sex not in valid_sexes:
            raise AnalyticsValidationError(
                f"Invalid sex '{sex}'. Expected one of {sorted(valid_sexes)}."
            )

        df = data.cirrhosis_archive[data.cirrhosis_archive["sex"] == sex].copy()
        codes_df = (
            df[["country_code", "country_name"]]
            .drop_duplicates()
            .sort_values("country_name")
        )
        available_codes = [
            {
                "spatial_type": "COUNTRY",
                "spatial_code": str(r["country_code"]),
                "spatial_name": str(r["country_name"]),
            }
            for _, r in codes_df.iterrows()
        ]

        if start_year is not None:
            df = df[df["year"] >= start_year]
        if end_year is not None:
            df = df[df["year"] <= end_year]

        if spatial_code:
            norm_code = spatial_code.strip().upper()
            df = df[df["country_code"].str.upper() == norm_code]
            if df.empty:
                raise AnalyticsNotFoundError(
                    f"No archived cirrhosis trend records found for '{spatial_code}'."
                )
            df = df.sort_values("year")
            series = [
                TrendPoint(
                    spatial_type="COUNTRY",
                    spatial_code=str(r["country_code"]),
                    spatial_name=str(r["country_name"]),
                    year=int(r["year"]),
                    rate_per_100k=round(float(r["rate_per_100k"]), 2),
                    sex=str(r["sex"]),
                )
                for _, r in df.iterrows()
            ]
        else:
            if region:
                available_regions = sorted(df["region"].dropna().unique().tolist())
                if region not in available_regions:
                    raise AnalyticsValidationError(
                        f"Unknown WHO region '{region}'. Expected one of {available_regions}."
                    )
                df = df[df["region"] == region]

            grouped = (
                df.groupby(["region", "year"], as_index=False)["rate_per_100k"]
                .mean()
                .sort_values(["region", "year"])
            )
            series = [
                TrendPoint(
                    spatial_type="REGION_MEAN",
                    spatial_code=str(r["region"]),
                    spatial_name=str(r["region"]),
                    year=int(r["year"]),
                    rate_per_100k=round(float(r["rate_per_100k"]), 2),
                    sex=sex,
                )
                for _, r in grouped.iterrows()
            ]

        arch_meta = data.metadata["datasets"]["cirrhosis_historical_archive"]
        years = sorted({pt.year for pt in series}) if series else list(arch_meta["years"])
        return MortalityTrendsResponse(
            indicator_code=arch_meta["indicator_code"],
            indicator_title=arch_meta["title"],
            unit=arch_meta["unit"],
            source=SOURCE_ATTRIBUTION,
            year_range=[int(min(years)), int(max(years))],
            available_spatial_codes=available_codes,
            series=series,
        )

    def get_age_groups(
        self,
        *,
        region: str | None = None,
        sex: str = "Both Sexes",
        by_region: bool = False,
    ) -> AgeGroupsResponse:
        """Return cirrhosis mortality summary statistics for available WHO age brackets."""
        data = self._data()
        df = data.cirrhosis_2019.copy()
        available_regions = sorted(df["region"].dropna().unique().tolist())

        valid_sexes = {"Both Sexes", "Female", "Male"}
        if sex not in valid_sexes:
            raise AnalyticsValidationError(
                f"Invalid sex '{sex}'. Expected one of {sorted(valid_sexes)}."
            )
        if region and region not in available_regions:
            raise AnalyticsValidationError(
                f"Unknown WHO region '{region}'. Expected one of {available_regions}."
            )

        filtered = df[df["sex"] == sex].copy()
        if region:
            filtered = filtered[filtered["region"] == region]

        groups: list[AgeGroupAggregate] = []
        if region or by_region:
            grouped = filtered.groupby(["age_group", "region"], as_index=False)
            for (age_grp, reg), sub in grouped:
                groups.append(
                    AgeGroupAggregate(
                        age_group=str(age_grp),
                        region=str(reg),
                        country_count=int(sub["country_code"].nunique()),
                        mean_rate_per_100k=round(float(sub["rate_per_100k"].mean()), 2),
                        median_rate_per_100k=round(float(sub["rate_per_100k"].median()), 2),
                        min_rate_per_100k=round(float(sub["rate_per_100k"].min()), 2),
                        max_rate_per_100k=round(float(sub["rate_per_100k"].max()), 2),
                    )
                )
        else:
            grouped = filtered.groupby("age_group", as_index=False)
            for age_grp, sub in grouped:
                groups.append(
                    AgeGroupAggregate(
                        age_group=str(age_grp),
                        region="All Regions",
                        country_count=int(sub["country_code"].nunique()),
                        mean_rate_per_100k=round(float(sub["rate_per_100k"].mean()), 2),
                        median_rate_per_100k=round(float(sub["rate_per_100k"].median()), 2),
                        min_rate_per_100k=round(float(sub["rate_per_100k"].min()), 2),
                        max_rate_per_100k=round(float(sub["rate_per_100k"].max()), 2),
                    )
                )

        groups.sort(key=lambda g: (g.region, g.age_group))
        c19_meta = data.metadata["datasets"]["cirrhosis_2019"]
        return AgeGroupsResponse(
            indicator_code=c19_meta["indicator_code"],
            indicator_title=c19_meta["title"],
            unit=c19_meta["unit"],
            year=2019,
            sex_filter=sex,
            source=SOURCE_ATTRIBUTION,
            groups=groups,
            unavailable_note=(
                "WHO GHO SA_0000001457 publishes only '15+ years' and 'All ages'; "
                "granular 5-year age brackets are unavailable in this indicator."
            ),
        )

    def get_gender_analytics(
        self,
        *,
        region: str | None = None,
        age_group: str = "All ages",
        by_region: bool = False,
    ) -> GenderAnalyticsResponse:
        """Return cirrhosis mortality summary statistics stratified by sex."""
        data = self._data()
        df = data.cirrhosis_2019.copy()
        available_regions = sorted(df["region"].dropna().unique().tolist())

        valid_ages = {"All ages", "15+ years"}
        if age_group not in valid_ages:
            raise AnalyticsValidationError(
                f"Invalid age_group '{age_group}'. Expected one of {sorted(valid_ages)}."
            )
        if region and region not in available_regions:
            raise AnalyticsValidationError(
                f"Unknown WHO region '{region}'. Expected one of {available_regions}."
            )

        filtered = df[df["age_group"] == age_group].copy()
        if region:
            filtered = filtered[filtered["region"] == region]

        groups: list[GenderAggregate] = []
        if region or by_region:
            grouped = filtered.groupby(["sex", "region"], as_index=False)
            for (sex_val, reg), sub in grouped:
                groups.append(
                    GenderAggregate(
                        sex=str(sex_val),
                        region=str(reg),
                        country_count=int(sub["country_code"].nunique()),
                        mean_rate_per_100k=round(float(sub["rate_per_100k"].mean()), 2),
                        median_rate_per_100k=round(float(sub["rate_per_100k"].median()), 2),
                        min_rate_per_100k=round(float(sub["rate_per_100k"].min()), 2),
                        max_rate_per_100k=round(float(sub["rate_per_100k"].max()), 2),
                    )
                )
        else:
            grouped = filtered.groupby("sex", as_index=False)
            for sex_val, sub in grouped:
                groups.append(
                    GenderAggregate(
                        sex=str(sex_val),
                        region="All Regions",
                        country_count=int(sub["country_code"].nunique()),
                        mean_rate_per_100k=round(float(sub["rate_per_100k"].mean()), 2),
                        median_rate_per_100k=round(float(sub["rate_per_100k"].median()), 2),
                        min_rate_per_100k=round(float(sub["rate_per_100k"].min()), 2),
                        max_rate_per_100k=round(float(sub["rate_per_100k"].max()), 2),
                    )
                )

        sex_order = {"Both Sexes": 0, "Male": 1, "Female": 2}
        groups.sort(key=lambda g: (g.region, sex_order.get(g.sex, 9)))
        c19_meta = data.metadata["datasets"]["cirrhosis_2019"]
        return GenderAnalyticsResponse(
            indicator_code=c19_meta["indicator_code"],
            indicator_title=c19_meta["title"],
            unit=c19_meta["unit"],
            year=2019,
            age_group_filter=age_group,
            source=SOURCE_ATTRIBUTION,
            groups=groups,
        )

    def get_country_comparison(
        self,
        *,
        countries: list[str],
        age_group: str = "All ages",
    ) -> CountryComparisonResponse:
        """Compare multiple ISO-3 countries side-by-side without mixing incompatible units."""
        valid_ages = {"All ages", "15+ years"}
        if age_group not in valid_ages:
            raise AnalyticsValidationError(
                f"Invalid age_group '{age_group}'. Expected one of {sorted(valid_ages)}."
            )

        cleaned: list[str] = []
        seen: set[str] = set()
        for raw in countries:
            code = raw.strip().upper()
            if code and code not in seen:
                seen.add(code)
                cleaned.append(code)

        if not cleaned:
            raise AnalyticsValidationError("At least one ISO-3 country code must be provided.")
        if len(cleaned) > 25:
            raise AnalyticsValidationError("A maximum of 25 countries may be compared per request.")

        data = self._data()
        c19 = data.cirrhosis_2019[data.cirrhosis_2019["age_group"] == age_group]
        hbv = data.hbv_2022
        hep = data.hepatitis_trends[data.hepatitis_trends["spatial_type"] == "COUNTRY"]

        rows: list[CountryComparisonRow] = []
        missing: list[str] = []

        for code in cleaned:
            c19_sub = c19[c19["country_code"] == code]
            hbv_sub = hbv[hbv["country_code"] == code]
            hep_sub = hep[hep["spatial_code"] == code].sort_values("year")

            if c19_sub.empty and hbv_sub.empty and hep_sub.empty:
                missing.append(code)
                continue

            if not c19_sub.empty:
                country_name = str(c19_sub.iloc[0]["country_name"])
                region = str(c19_sub.iloc[0]["region"])
            elif not hbv_sub.empty:
                country_name = str(hbv_sub.iloc[0]["country_name"])
                region = str(hbv_sub.iloc[0]["region"])
            else:
                country_name = str(hep_sub.iloc[-1]["spatial_name"])
                region = "Unknown"

            sex_rates = c19_sub.set_index("sex")["rate_per_100k"].to_dict()
            latest_hep_rate = None
            latest_hep_year = None
            if not hep_sub.empty:
                last_hep = hep_sub.iloc[-1]
                latest_hep_rate = round(float(last_hep["rate_per_100k"]), 2)
                latest_hep_year = int(last_hep["year"])

            rows.append(
                CountryComparisonRow(
                    country_code=code,
                    country_name=country_name,
                    region=region,
                    cirrhosis_rate_both_sexes_2019_per_100k=(
                        round(float(sex_rates["Both Sexes"]), 2)
                        if "Both Sexes" in sex_rates
                        else None
                    ),
                    cirrhosis_rate_male_2019_per_100k=(
                        round(float(sex_rates["Male"]), 2) if "Male" in sex_rates else None
                    ),
                    cirrhosis_rate_female_2019_per_100k=(
                        round(float(sex_rates["Female"]), 2) if "Female" in sex_rates else None
                    ),
                    hbv_deaths_2022_count=(
                        round(float(hbv_sub.iloc[0]["deaths"]), 1)
                        if not hbv_sub.empty
                        else None
                    ),
                    latest_hepatitis_rate_per_100k=latest_hep_rate,
                    latest_hepatitis_year=latest_hep_year,
                )
            )

        if not rows:
            raise AnalyticsNotFoundError(
                f"None of the requested countries were found: {', '.join(cleaned)}."
            )

        return CountryComparisonResponse(
            source=SOURCE_ATTRIBUTION,
            cirrhosis_indicator="SA_0000001457 (2019 age-standardized deaths per 100,000)",
            hbv_indicator="HEPATITIS_HBV_DEATHS_NUM (2022 absolute HBV deaths)",
            hepatitis_trend_indicator="HEPATITIS_DEATHS_RATE (latest chronic HBV+HCV rate per 100,000)",
            age_group_filter=age_group,
            requested_countries=cleaned,
            missing_countries=missing,
            countries=rows,
        )
