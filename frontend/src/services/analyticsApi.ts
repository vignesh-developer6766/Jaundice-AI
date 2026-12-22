import type {
  AgeGroupsResponse,
  AnalyticsOverviewResponse,
  CountryAnalyticsResponse,
  CountryComparisonResponse,
  GenderAnalyticsResponse,
  MortalityTrendsResponse,
} from '../types/research';
import { buildQueryString, requestJson } from './api.ts';

export async function fetchAnalyticsOverview(
  signal?: AbortSignal,
  baseUrlOverride?: string
): Promise<AnalyticsOverviewResponse> {
  return requestJson<AnalyticsOverviewResponse>('/api/v1/analytics/overview', {
    signal,
    baseUrlOverride,
  });
}

export interface CountryQueryFilters {
  region?: string;
  sex?: string;
  age_group?: string;
  search?: string;
  sort_by?: 'rate' | 'hbv_deaths' | 'country_name';
  sort_order?: 'asc' | 'desc';
  limit?: number;
}

export async function fetchAnalyticsCountries(
  filters: CountryQueryFilters = {},
  signal?: AbortSignal,
  baseUrlOverride?: string
): Promise<CountryAnalyticsResponse> {
  const query = buildQueryString({
    region: filters.region,
    sex: filters.sex,
    age_group: filters.age_group,
    search: filters.search,
    sort_by: filters.sort_by,
    sort_order: filters.sort_order,
    limit: filters.limit,
  });
  return requestJson<CountryAnalyticsResponse>(`/api/v1/analytics/countries${query}`, {
    signal,
    baseUrlOverride,
  });
}

export interface TrendQueryFilters {
  indicator?: 'hepatitis' | 'cirrhosis_archive';
  spatial_type?: 'GLOBAL' | 'REGION' | 'COUNTRY' | 'ALL';
  spatial_code?: string;
  region?: string;
  sex?: string;
  start_year?: number;
  end_year?: number;
}

export async function fetchMortalityTrends(
  filters: TrendQueryFilters = {},
  signal?: AbortSignal,
  baseUrlOverride?: string
): Promise<MortalityTrendsResponse> {
  const query = buildQueryString({
    indicator: filters.indicator,
    spatial_type: filters.spatial_type,
    spatial_code: filters.spatial_code,
    region: filters.region,
    sex: filters.sex,
    start_year: filters.start_year,
    end_year: filters.end_year,
  });
  return requestJson<MortalityTrendsResponse>(
    `/api/v1/analytics/mortality-trends${query}`,
    { signal, baseUrlOverride }
  );
}

export async function fetchAgeGroups(
  params: { region?: string; sex?: string; by_region?: boolean } = {},
  signal?: AbortSignal,
  baseUrlOverride?: string
): Promise<AgeGroupsResponse> {
  const query = buildQueryString(params);
  return requestJson<AgeGroupsResponse>(`/api/v1/analytics/age-groups${query}`, {
    signal,
    baseUrlOverride,
  });
}

export async function fetchGenderAnalytics(
  params: { region?: string; age_group?: string; by_region?: boolean } = {},
  signal?: AbortSignal,
  baseUrlOverride?: string
): Promise<GenderAnalyticsResponse> {
  const query = buildQueryString(params);
  return requestJson<GenderAnalyticsResponse>(`/api/v1/analytics/gender${query}`, {
    signal,
    baseUrlOverride,
  });
}

export async function fetchCountryComparison(
  countries: string[],
  ageGroup = 'All ages',
  signal?: AbortSignal,
  baseUrlOverride?: string
): Promise<CountryComparisonResponse> {
  const query = buildQueryString({
    countries: countries.join(','),
    age_group: ageGroup,
  });
  return requestJson<CountryComparisonResponse>(
    `/api/v1/analytics/country-comparison${query}`,
    { signal, baseUrlOverride }
  );
}
