"""Pydantic response schemas for Global Public-Health Mortality Analytics (Phase 10)."""

from __future__ import annotations

from pydantic import BaseModel, Field


class AnalyticsDatasetInfo(BaseModel):
    """Metadata summary for one processed WHO GHO indicator table."""

    key: str
    indicator_code: str
    title: str
    unit: str
    clean_rows: int
    missing_numeric_values: int
    years: list[int]
    countries: int | None = None


class AnalyticsOverviewResponse(BaseModel):
    """Summary metrics and provenance for GET /api/v1/analytics/overview."""

    source: str
    api_base_url: str
    license_and_terms: str
    processed_at_utc: str
    datasets: list[AnalyticsDatasetInfo]
    total_cirrhosis_countries_2019: int
    cirrhosis_global_mean_both_sexes_all_ages_2019: float
    highest_cirrhosis_country_2019: dict[str, str | float]
    lowest_cirrhosis_country_2019: dict[str, str | float]
    latest_global_hepatitis_rate_per_100k: dict[str, int | float]
    total_hbv_deaths_2022_across_reporting_countries: float
    unavailable_indicators: list[str]
    disclaimer: str


class CountryCirrhosisRecord(BaseModel):
    """Single filtered country observation for cirrhosis or HBV deaths."""

    country_code: str
    country_name: str
    region: str
    year: int
    sex: str
    age_group: str
    cirrhosis_rate_per_100k: float
    hbv_deaths_2022: float | None = Field(
        default=None,
        description="Absolute HBV deaths in 2022 when country is present in HEPATITIS_HBV_DEATHS_NUM.",
    )


class CountryAnalyticsResponse(BaseModel):
    """Response payload for GET /api/v1/analytics/countries."""

    indicator_code: str
    indicator_title: str
    unit: str
    source: str
    total_matching: int
    available_regions: list[str]
    records: list[CountryCirrhosisRecord]


class TrendPoint(BaseModel):
    """One yearly mortality data point for a country, WHO region, or global aggregate."""

    spatial_type: str
    spatial_code: str
    spatial_name: str
    year: int
    rate_per_100k: float
    sex: str | None = None
    data_nature: str | None = None


class MortalityTrendsResponse(BaseModel):
    """Response payload for GET /api/v1/analytics/mortality-trends."""

    indicator_code: str
    indicator_title: str
    unit: str
    source: str
    year_range: list[int]
    available_spatial_codes: list[dict[str, str]]
    series: list[TrendPoint]


class MortalityRecord(BaseModel):
    """One mortality statistic with its source indicator and dimensional coverage."""

    indicator_code: str
    indicator_title: str
    country_code: str
    country_name: str
    region: str
    year: int
    sex: str | None = None
    age_group: str | None = None
    value: float
    unit: str


class MortalityResponse(BaseModel):
    """Distinct WHO mortality observations matching requested filters."""

    source: str
    requested_filters: dict[str, str | int | None]
    available_indicators: list[str]
    unavailable_note: str
    records: list[MortalityRecord]


class AgeGroupAggregate(BaseModel):
    """Summary rate statistics across available WHO cirrhosis age groups."""

    age_group: str
    region: str
    country_count: int
    mean_rate_per_100k: float
    median_rate_per_100k: float
    min_rate_per_100k: float
    max_rate_per_100k: float


class AgeGroupsResponse(BaseModel):
    """Response payload for GET /api/v1/analytics/age-groups."""

    indicator_code: str
    indicator_title: str
    unit: str
    year: int
    sex_filter: str
    source: str
    groups: list[AgeGroupAggregate]
    unavailable_note: str


class GenderAggregate(BaseModel):
    """Summary rate statistics across Female, Male, and Both Sexes."""

    sex: str
    region: str
    country_count: int
    mean_rate_per_100k: float
    median_rate_per_100k: float
    min_rate_per_100k: float
    max_rate_per_100k: float


class GenderAnalyticsResponse(BaseModel):
    """Response payload for GET /api/v1/analytics/gender."""

    indicator_code: str
    indicator_title: str
    unit: str
    year: int
    age_group_filter: str
    source: str
    groups: list[GenderAggregate]


class CountryComparisonRow(BaseModel):
    """Side-by-side country record combining distinct non-mixed WHO indicators."""

    country_code: str
    country_name: str
    region: str
    cirrhosis_rate_both_sexes_2019_per_100k: float | None = None
    cirrhosis_rate_male_2019_per_100k: float | None = None
    cirrhosis_rate_female_2019_per_100k: float | None = None
    hbv_deaths_2022_count: float | None = None
    latest_hepatitis_rate_per_100k: float | None = None
    latest_hepatitis_year: int | None = None


class CountryComparisonResponse(BaseModel):
    """Response payload for GET /api/v1/analytics/country-comparison."""

    source: str
    cirrhosis_indicator: str
    hbv_indicator: str
    hepatitis_trend_indicator: str
    age_group_filter: str
    requested_countries: list[str]
    missing_countries: list[str]
    countries: list[CountryComparisonRow]
