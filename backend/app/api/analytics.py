"""FastAPI routes for Module C Global Public-Health Mortality Analytics (Phase 10)."""

from __future__ import annotations

import logging
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query

from backend.app.schemas.analytics_schema import (
    AgeGroupsResponse,
    AnalyticsOverviewResponse,
    CountryAnalyticsResponse,
    CountryComparisonResponse,
    GenderAnalyticsResponse,
    MortalityTrendsResponse,
)
from backend.app.services.analytics_service import (
    AnalyticsDataUnavailableError,
    AnalyticsNotFoundError,
    AnalyticsValidationError,
    PublicHealthAnalyticsService,
)

logger = logging.getLogger("jaundice_ai.analytics")

router = APIRouter(prefix="/api/v1/analytics", tags=["Global Analytics"])


def get_analytics_service() -> PublicHealthAnalyticsService:
    """FastAPI dependency returning the WHO GHO analytics service instance."""
    return PublicHealthAnalyticsService()


def _handle_analytics_error(exc: Exception) -> HTTPException:
    if isinstance(exc, AnalyticsValidationError):
        return HTTPException(status_code=422, detail=str(exc))
    if isinstance(exc, AnalyticsNotFoundError):
        return HTTPException(status_code=404, detail=str(exc))
    if isinstance(exc, AnalyticsDataUnavailableError):
        logger.warning("Analytics dataset unavailable: %s", exc)
        return HTTPException(
            status_code=503,
            detail="Public-health analytics data is temporarily unavailable.",
        )
    logger.exception("Unexpected analytics error")
    return HTTPException(
        status_code=500,
        detail="Unable to compute public-health analytics at this time.",
    )


@router.get("/overview", response_model=AnalyticsOverviewResponse)
def analytics_overview(
    service: PublicHealthAnalyticsService = Depends(get_analytics_service),
) -> AnalyticsOverviewResponse:
    """Return inventory, attribution, key figures, and unavailable indicator notices."""
    try:
        return service.get_overview()
    except Exception as exc:
        raise _handle_analytics_error(exc) from exc


@router.get("/countries", response_model=CountryAnalyticsResponse)
def analytics_countries(
    region: str | None = Query(default=None, description="Optional WHO region filter."),
    sex: str = Query(default="Both Sexes", description="Both Sexes, Male, or Female."),
    age_group: str = Query(default="All ages", description="All ages or 15+ years."),
    search: str | None = Query(default=None, description="Country name or ISO-3 substring."),
    sort_by: Literal["rate", "hbv_deaths", "country_name"] = Query(default="rate"),
    sort_order: Literal["asc", "desc"] = Query(default="desc"),
    limit: int = Query(default=50, ge=1, le=250),
    service: PublicHealthAnalyticsService = Depends(get_analytics_service),
) -> CountryAnalyticsResponse:
    """Return filtered 2019 country cirrhosis rates alongside 2022 HBV death counts."""
    try:
        return service.get_countries(
            region=region,
            sex=sex,
            age_group=age_group,
            search=search,
            sort_by=sort_by,
            sort_order=sort_order,
            limit=limit,
        )
    except Exception as exc:
        raise _handle_analytics_error(exc) from exc


@router.get("/mortality-trends", response_model=MortalityTrendsResponse)
def analytics_mortality_trends(
    indicator: Literal["hepatitis", "cirrhosis_archive"] = Query(
        default="hepatitis",
        description="hepatitis (2015-2024) or cirrhosis_archive (2000-2005, 2012).",
    ),
    spatial_type: Literal["GLOBAL", "REGION", "COUNTRY", "ALL"] = Query(default="GLOBAL"),
    spatial_code: str | None = Query(default=None, description="Optional ISO-3 or WHO region code."),
    region: str | None = Query(default=None, description="Optional region for archived cirrhosis."),
    sex: str = Query(default="Both Sexes", description="Sex filter for archived cirrhosis trends."),
    start_year: int | None = Query(default=None, ge=1990, le=2030),
    end_year: int | None = Query(default=None, ge=1990, le=2030),
    service: PublicHealthAnalyticsService = Depends(get_analytics_service),
) -> MortalityTrendsResponse:
    """Return yearly mortality trends without mixing incompatible WHO indicators."""
    try:
        return service.get_mortality_trends(
            indicator=indicator,
            spatial_type=spatial_type,
            spatial_code=spatial_code,
            region=region,
            sex=sex,
            start_year=start_year,
            end_year=end_year,
        )
    except Exception as exc:
        raise _handle_analytics_error(exc) from exc


@router.get("/age-groups", response_model=AgeGroupsResponse)
def analytics_age_groups(
    region: str | None = Query(default=None, description="Optional WHO region filter."),
    sex: str = Query(default="Both Sexes", description="Both Sexes, Male, or Female."),
    by_region: bool = Query(default=False, description="Break down age groups by WHO region."),
    service: PublicHealthAnalyticsService = Depends(get_analytics_service),
) -> AgeGroupsResponse:
    """Return 2019 cirrhosis rate summaries for published WHO age categories."""
    try:
        return service.get_age_groups(region=region, sex=sex, by_region=by_region)
    except Exception as exc:
        raise _handle_analytics_error(exc) from exc


@router.get("/gender", response_model=GenderAnalyticsResponse)
def analytics_gender(
    region: str | None = Query(default=None, description="Optional WHO region filter."),
    age_group: str = Query(default="All ages", description="All ages or 15+ years."),
    by_region: bool = Query(default=False, description="Break down sex groups by WHO region."),
    service: PublicHealthAnalyticsService = Depends(get_analytics_service),
) -> GenderAnalyticsResponse:
    """Return 2019 cirrhosis rate summaries stratified by sex."""
    try:
        return service.get_gender_analytics(
            region=region,
            age_group=age_group,
            by_region=by_region,
        )
    except Exception as exc:
        raise _handle_analytics_error(exc) from exc


@router.get("/country-comparison", response_model=CountryComparisonResponse)
def analytics_country_comparison(
    countries: list[str] = Query(
        default=["IND", "USA", "CHN", "BRA"],
        description="ISO-3 country codes (comma-separated or repeated query params).",
    ),
    age_group: str = Query(default="All ages", description="All ages or 15+ years."),
    service: PublicHealthAnalyticsService = Depends(get_analytics_service),
) -> CountryComparisonResponse:
    """Compare selected ISO-3 countries side-by-side across distinct WHO indicators."""
    expanded_codes: list[str] = []
    for item in countries:
        expanded_codes.extend(part for part in item.split(","))

    try:
        return service.get_country_comparison(countries=expanded_codes, age_group=age_group)
    except Exception as exc:
        raise _handle_analytics_error(exc) from exc
