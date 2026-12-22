"""Automated Phase 10 FastAPI tests for Global Public-Health Analytics routes."""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.app.api.analytics import get_analytics_service, router as analytics_router
from backend.app.schemas.analytics_schema import (
    AgeGroupsResponse,
    AnalyticsOverviewResponse,
    CountryAnalyticsResponse,
    CountryComparisonResponse,
    GenderAnalyticsResponse,
    MortalityTrendsResponse,
)
from backend.app.services.analytics_service import PublicHealthAnalyticsService


def _build_client(service: PublicHealthAnalyticsService | None = None) -> TestClient:
    app = FastAPI()
    app.include_router(analytics_router)
    if service is not None:
        app.dependency_overrides[get_analytics_service] = lambda: service
    return TestClient(app)


def test_analytics_overview_returns_real_who_inventory():
    client = _build_client()
    response = client.get("/api/v1/analytics/overview")
    assert response.status_code == 200
    parsed = AnalyticsOverviewResponse.model_validate(response.json())

    assert "World Health Organization" in parsed.source
    assert "CC BY 4.0" in parsed.license_and_terms
    assert parsed.total_cirrhosis_countries_2019 == 180
    assert len(parsed.datasets) == 4
    assert parsed.latest_global_hepatitis_rate_per_100k["year"] == 2024
    assert len(parsed.unavailable_indicators) >= 3
    assert "not individual patient prognosis" in parsed.disclaimer.lower()


def test_analytics_countries_filters_sorting_and_validation():
    client = _build_client()

    res = client.get(
        "/api/v1/analytics/countries",
        params={"region": "South-East Asia", "sex": "Both Sexes", "age_group": "All ages", "limit": 20},
    )
    assert res.status_code == 200
    parsed = CountryAnalyticsResponse.model_validate(res.json())
    assert parsed.indicator_code == "SA_0000001457"
    assert parsed.total_matching > 0
    assert all(r.region == "South-East Asia" for r in parsed.records)
    rates = [r.cirrhosis_rate_per_100k for r in parsed.records]
    assert rates == sorted(rates, reverse=True)

    search_res = client.get("/api/v1/analytics/countries", params={"search": "IND"})
    assert search_res.status_code == 200
    codes = {r["country_code"] for r in search_res.json()["records"]}
    assert "IND" in codes

    bad_sex = client.get("/api/v1/analytics/countries", params={"sex": "Other"})
    assert bad_sex.status_code == 422

    bad_region = client.get("/api/v1/analytics/countries", params={"region": "Atlantis"})
    assert bad_region.status_code == 422


def test_analytics_mortality_trends_both_indicators():
    client = _build_client()

    hep_global = client.get(
        "/api/v1/analytics/mortality-trends",
        params={"indicator": "hepatitis", "spatial_type": "GLOBAL"},
    )
    assert hep_global.status_code == 200
    hep_parsed = MortalityTrendsResponse.model_validate(hep_global.json())
    assert hep_parsed.indicator_code == "HEPATITIS_DEATHS_RATE"
    assert hep_parsed.year_range == [2015, 2024]
    assert len(hep_parsed.series) == 10
    assert [p.year for p in hep_parsed.series] == list(range(2015, 2025))

    hep_region = client.get(
        "/api/v1/analytics/mortality-trends",
        params={"indicator": "hepatitis", "spatial_type": "REGION", "start_year": 2020, "end_year": 2022},
    )
    assert hep_region.status_code == 200
    assert all(2020 <= p["year"] <= 2022 for p in hep_region.json()["series"])
    assert len(hep_region.json()["series"]) == 18  # 6 WHO regions * 3 years

    arch_country = client.get(
        "/api/v1/analytics/mortality-trends",
        params={"indicator": "cirrhosis_archive", "spatial_code": "BRA", "sex": "Both Sexes"},
    )
    assert arch_country.status_code == 200
    arch_parsed = MortalityTrendsResponse.model_validate(arch_country.json())
    assert arch_parsed.indicator_code == "SA_0000001457_ARCHIVED"
    assert all(p.spatial_code == "BRA" for p in arch_parsed.series)

    arch_regions = client.get(
        "/api/v1/analytics/mortality-trends",
        params={"indicator": "cirrhosis_archive", "sex": "Both Sexes"},
    )
    assert arch_regions.status_code == 200
    assert len(arch_regions.json()["series"]) > 0

    missing_arch = client.get(
        "/api/v1/analytics/mortality-trends",
        params={"indicator": "cirrhosis_archive", "spatial_code": "ZZZ"},
    )
    assert missing_arch.status_code == 404

    bad_years = client.get(
        "/api/v1/analytics/mortality-trends",
        params={"start_year": 2024, "end_year": 2018},
    )
    assert bad_years.status_code == 422


def test_analytics_age_groups_and_gender_endpoints():
    client = _build_client()

    age_res = client.get("/api/v1/analytics/age-groups")
    assert age_res.status_code == 200
    age_parsed = AgeGroupsResponse.model_validate(age_res.json())
    assert {g.age_group for g in age_parsed.groups} == {"15+ years", "All ages"}
    assert all(g.country_count == 180 for g in age_parsed.groups)
    assert "5-year age brackets" in age_parsed.unavailable_note

    age_by_reg = client.get("/api/v1/analytics/age-groups", params={"by_region": True})
    assert age_by_reg.status_code == 200
    assert len(age_by_reg.json()["groups"]) == 12  # 6 regions * 2 age groups

    gender_res = client.get("/api/v1/analytics/gender")
    assert gender_res.status_code == 200
    gender_parsed = GenderAnalyticsResponse.model_validate(gender_res.json())
    assert [g.sex for g in gender_parsed.groups] == ["Both Sexes", "Male", "Female"]
    assert all(g.country_count == 180 for g in gender_parsed.groups)

    by_sex = {g.sex: g.mean_rate_per_100k for g in gender_parsed.groups}
    assert by_sex["Male"] > by_sex["Female"]


def test_analytics_country_comparison_and_missing_handling():
    client = _build_client()

    res = client.get(
        "/api/v1/analytics/country-comparison",
        params={"countries": "IND,USA,CHN,ZZZ"},
    )
    assert res.status_code == 200
    parsed = CountryComparisonResponse.model_validate(res.json())
    assert [c.country_code for c in parsed.countries] == ["IND", "USA", "CHN"]
    assert parsed.missing_countries == ["ZZZ"]
    assert all(c.cirrhosis_rate_both_sexes_2019_per_100k is not None for c in parsed.countries)

    not_found = client.get("/api/v1/analytics/country-comparison", params={"countries": "XXX,YYY"})
    assert not_found.status_code == 404

    empty = client.get("/api/v1/analytics/country-comparison", params={"countries": " , "})
    assert empty.status_code == 422


def test_analytics_missing_data_returns_safe_503_without_path_leakage(tmp_path):
    missing_dir = tmp_path / "nonexistent_public_health_data"
    broken_service = PublicHealthAnalyticsService(processed_dir=missing_dir)
    client = _build_client(service=broken_service)

    for path in (
        "/api/v1/analytics/overview",
        "/api/v1/analytics/countries",
        "/api/v1/analytics/mortality-trends",
        "/api/v1/analytics/age-groups",
        "/api/v1/analytics/gender",
        "/api/v1/analytics/country-comparison",
    ):
        res = client.get(path)
        assert res.status_code == 503
        detail = res.json()["detail"]
        assert "nonexistent_public_health_data" not in detail
        assert "/" not in detail and "\\" not in detail
