import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { GitCompareArrows, Globe2, RefreshCw, TrendingUp, Users } from 'lucide-react';
import { HorizontalBarChart } from '../components/analytics/HorizontalBarChart';
import { TrendLineChart } from '../components/analytics/TrendLineChart';
import { DisclaimerBanner } from '../components/common/DisclaimerBanner';
import { PageHeader } from '../components/common/PageHeader';
import { StatCard } from '../components/common/StatCard';
import { StatusAlert } from '../components/common/StatusAlert';
import {
  fetchAgeGroups,
  fetchAnalyticsCountries,
  fetchAnalyticsOverview,
  fetchGenderAnalytics,
  fetchMortalityTrends,
} from '../services/analyticsApi';
import type { ApiClientError } from '../services/api';
import { isApiConfigured } from '../services/predictionApi';
import type {
  AgeGroupsResponse,
  AnalyticsOverviewResponse,
  CountryAnalyticsResponse,
  GenderAnalyticsResponse,
  MortalityTrendsResponse,
} from '../types/research';
import styles from './ResearchPages.module.css';

export function AnalyticsPage() {
  const [overview, setOverview] = useState<AnalyticsOverviewResponse | null>(null);
  const [countriesData, setCountriesData] = useState<CountryAnalyticsResponse | null>(null);
  const [trendsData, setTrendsData] = useState<MortalityTrendsResponse | null>(null);
  const [ageData, setAgeData] = useState<AgeGroupsResponse | null>(null);
  const [genderData, setGenderData] = useState<GenderAnalyticsResponse | null>(null);

  const [regionFilter, setRegionFilter] = useState<string>('');
  const [sexFilter, setSexFilter] = useState<string>('Both Sexes');
  const [ageFilter, setAgeFilter] = useState<string>('All ages');
  const [trendIndicator, setTrendIndicator] = useState<'hepatitis' | 'cirrhosis_archive'>(
    'hepatitis'
  );
  const [trendScope, setTrendScope] = useState<'GLOBAL' | 'REGION'>('REGION');
  const [trendYear, setTrendYear] = useState<string>('');
  const [searchQuery, setSearchQuery] = useState<string>('');

  const [loading, setLoading] = useState<boolean>(isApiConfigured());
  const [errorMsg, setErrorMsg] = useState<string | null>(() =>
    isApiConfigured()
      ? null
      : 'VITE_API_BASE_URL is not configured. Connect the FastAPI service to inspect WHO analytics.'
  );

  const runAnalyticsQuery = useCallback(
    async (signal?: AbortSignal) => {
      const [ov, co, tr, ag, ge] = await Promise.all([
        fetchAnalyticsOverview(signal),
        fetchAnalyticsCountries(
          {
            region: regionFilter || undefined,
            sex: sexFilter,
            age_group: ageFilter,
            search: searchQuery || undefined,
            limit: 25,
          },
          signal
        ),
        fetchMortalityTrends(
          {
            indicator: trendIndicator,
            spatial_type: trendScope,
            spatial_code:
              /^[A-Za-z]{3}$/.test(searchQuery.trim())
                ? searchQuery.trim().toUpperCase()
                : undefined,
            region: regionFilter || undefined,
            sex: sexFilter,
            start_year: trendYear ? Number(trendYear) : undefined,
            end_year: trendYear ? Number(trendYear) : undefined,
          },
          signal
        ),
        fetchAgeGroups({ region: regionFilter || undefined, sex: sexFilter }, signal),
        fetchGenderAnalytics({ region: regionFilter || undefined, age_group: ageFilter }, signal),
      ]);
      return { ov, co, tr, ag, ge };
    },
    [regionFilter, sexFilter, ageFilter, searchQuery, trendIndicator, trendScope, trendYear]
  );

  const loadAnalytics = useCallback(async () => {
    if (!isApiConfigured()) {
      setErrorMsg(
        'VITE_API_BASE_URL is not configured. Connect the FastAPI service to inspect WHO analytics.'
      );
      return;
    }
    setLoading(true);
    setErrorMsg(null);
    try {
      const { ov, co, tr, ag, ge } = await runAnalyticsQuery();
      setOverview(ov);
      setCountriesData(co);
      setTrendsData(tr);
      setAgeData(ag);
      setGenderData(ge);
    } catch (err) {
      const apiErr = err as ApiClientError;
      setErrorMsg(apiErr.message ?? 'Unable to load WHO mortality analytics.');
    } finally {
      setLoading(false);
    }
  }, [runAnalyticsQuery]);

  useEffect(() => {
    if (!isApiConfigured()) return;
    const controller = new AbortController();
    runAnalyticsQuery(controller.signal)
      .then(({ ov, co, tr, ag, ge }) => {
        setOverview(ov);
        setCountriesData(co);
        setTrendsData(tr);
        setAgeData(ag);
        setGenderData(ge);
        setErrorMsg(null);
        setLoading(false);
      })
      .catch((err) => {
        if (err instanceof DOMException && err.name === 'AbortError') return;
        const apiErr = err as ApiClientError;
        setErrorMsg(apiErr.message ?? 'Unable to load WHO mortality analytics.');
        setLoading(false);
      });
    return () => controller.abort();
  }, [runAnalyticsQuery]);

  const availableRegions = countriesData?.available_regions ?? [];

  return (
    <div className={styles.page}>
      <PageHeader
        eyebrow="Module C — Public-Health Surveillance"
        title="Global Liver &amp; Hepatitis Mortality Analytics"
        subtitle="Verified World Health Organization Global Health Observatory (WHO GHO) indicators kept strictly separate from individual patient ML predictions."
        actions={
          <>
            <Link to="/country-comparison" className="btn btn-subtle">
              <GitCompareArrows size={16} aria-hidden="true" />
              Country Comparison
            </Link>
            <button
              type="button"
              className="btn btn-secondary"
              onClick={() => void loadAnalytics()}
              disabled={loading}
            >
              <RefreshCw size={16} aria-hidden="true" />
              {loading ? 'Refreshing...' : 'Refresh Data'}
            </button>
          </>
        }
      />

      <DisclaimerBanner compact />

      {errorMsg ? (
        <StatusAlert variant="error" title="Public-Health Analytics Unavailable">
          <p>{errorMsg}</p>
        </StatusAlert>
      ) : null}

      {overview ? (
        <section aria-labelledby="ph-kpis" className={styles.section}>
          <h2 id="ph-kpis" className="visually-hidden">
            WHO GHO Headline Indicators
          </h2>
          <div className={styles.statsGrid}>
            <StatCard
              label="2019 Cirrhosis Mean Rate"
              value={`${overview.cirrhosis_global_mean_both_sexes_all_ages_2019} / 100k`}
              detail={`Unweighted mean across ${overview.total_cirrhosis_countries_2019} countries (Both Sexes, All ages)`}
              icon={<Globe2 size={18} />}
            />
            <StatCard
              label="Highest Country Rate (2019)"
              value={`${overview.highest_cirrhosis_country_2019.rate_per_100k} / 100k`}
              detail={`${overview.highest_cirrhosis_country_2019.country_name} (${overview.highest_cirrhosis_country_2019.country_code})`}
              icon={<TrendingUp size={18} />}
            />
            <StatCard
              label={`Global Hepatitis (${overview.latest_global_hepatitis_rate_per_100k.year})`}
              value={`${overview.latest_global_hepatitis_rate_per_100k.rate_per_100k} / 100k`}
              detail="WHO HEPATITIS_DEATHS_RATE (HBV + HCV)"
              icon={<TrendingUp size={18} />}
            />
            <StatCard
              label="2022 Reported HBV Deaths"
              value={overview.total_hbv_deaths_2022_across_reporting_countries.toLocaleString()}
              detail="Absolute counts across 159 reporting countries"
              icon={<Users size={18} />}
            />
          </div>
        </section>
      ) : null}

      <section aria-labelledby="filters-heading" className="card">
        <h2 id="filters-heading" style={{ marginBottom: '0.75rem' }}>
          Interactive WHO Dataset Filters
        </h2>
        <div className={styles.filterBar}>
          <div className={styles.filterField}>
            <label htmlFor="ph-region" className={styles.filterLabel}>
              WHO Region
            </label>
            <select
              id="ph-region"
              className={styles.controlInput}
              value={regionFilter}
              onChange={(e) => setRegionFilter(e.target.value)}
            >
              <option value="">All WHO Regions</option>
              {availableRegions.map((reg) => (
                <option key={reg} value={reg}>
                  {reg}
                </option>
              ))}
            </select>
          </div>

          <div className={styles.filterField}>
            <label htmlFor="ph-sex" className={styles.filterLabel}>
              Sex Stratification
            </label>
            <select
              id="ph-sex"
              className={styles.controlInput}
              value={sexFilter}
              onChange={(e) => setSexFilter(e.target.value)}
            >
              <option value="Both Sexes">Both Sexes</option>
              <option value="Male">Male</option>
              <option value="Female">Female</option>
            </select>
          </div>

          <div className={styles.filterField}>
            <label htmlFor="ph-age" className={styles.filterLabel}>
              Age Bracket (SA_0000001457)
            </label>
            <select
              id="ph-age"
              className={styles.controlInput}
              value={ageFilter}
              onChange={(e) => setAgeFilter(e.target.value)}
            >
              <option value="All ages">All ages</option>
              <option value="15+ years">15+ years</option>
            </select>
          </div>

          <div className={styles.filterField}>
            <label htmlFor="ph-trend-ind" className={styles.filterLabel}>
              Trend Indicator
            </label>
            <select
              id="ph-trend-ind"
              className={styles.controlInput}
              value={trendIndicator}
              onChange={(e) => {
                setTrendIndicator(e.target.value as 'hepatitis' | 'cirrhosis_archive');
                setTrendYear('');
              }}
            >
              <option value="hepatitis">Chronic Hepatitis Rate (2015–2024)</option>
              <option value="cirrhosis_archive">Archived Cirrhosis Rate (2000–2012)</option>
            </select>
          </div>

          <div className={styles.filterField}>
            <label htmlFor="ph-trend-year" className={styles.filterLabel}>
              Trend Year
            </label>
            <select
              id="ph-trend-year"
              className={styles.controlInput}
              value={trendYear}
              onChange={(e) => setTrendYear(e.target.value)}
            >
              <option value="">All Available Years</option>
              {trendIndicator === 'hepatitis'
                ? Array.from({ length: 10 }, (_, index) => 2015 + index).map((year) => (
                    <option key={year} value={year}>{year}</option>
                  ))
                : [2000, 2001, 2002, 2003, 2004, 2005, 2012].map((year) => (
                    <option key={year} value={year}>{year}</option>
                  ))}
            </select>
          </div>

          {trendIndicator === 'hepatitis' ? (
            <div className={styles.filterField}>
              <label htmlFor="ph-trend-scope" className={styles.filterLabel}>
                Spatial Scope
              </label>
              <select
                id="ph-trend-scope"
                className={styles.controlInput}
                value={trendScope}
                onChange={(e) => setTrendScope(e.target.value as 'GLOBAL' | 'REGION')}
              >
                <option value="REGION">All 6 WHO Regions</option>
                <option value="GLOBAL">Global Aggregate Only</option>
              </select>
            </div>
          ) : null}

          <div className={styles.filterField}>
            <label htmlFor="ph-search" className={styles.filterLabel}>
              Search Country / ISO-3
            </label>
            <input
              id="ph-search"
              type="text"
              className={styles.controlInput}
              placeholder="e.g. India or BRA"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
            />
          </div>
        </div>
      </section>

      {trendsData ? (
        <section aria-labelledby="trends-heading" className="card">
          <h2 id="trends-heading" style={{ marginBottom: '0.75rem' }}>
            Yearly Mortality Trend ({trendsData.year_range[0]}–{trendsData.year_range[1]})
          </h2>
          <TrendLineChart
            title={trendsData.indicator_title}
            caption={`Indicator ${trendsData.indicator_code} • Unit: ${trendsData.unit} • Source: ${trendsData.source}`}
            unitLabel={trendsData.unit}
            points={trendsData.series}
          />
        </section>
      ) : null}

      <div className={styles.twoCol}>
        {genderData ? (
          <section aria-labelledby="gender-dist-heading" className="card">
            <h2 id="gender-dist-heading" style={{ marginBottom: '0.75rem' }}>
              Sex Distribution (2019 Cirrhosis Rate)
            </h2>
            <HorizontalBarChart
              title={`Mean Death Rate by Sex (${genderData.age_group_filter})`}
              caption={`WHO ${genderData.indicator_code} across ${genderData.groups[0]?.country_count ?? 0} countries`}
              unitLabel="per 100k"
              items={genderData.groups.map((g, idx) => ({
                label: g.sex,
                value: g.mean_rate_per_100k,
                sublabel: `Median ${g.median_rate_per_100k.toFixed(2)} • Range ${g.min_rate_per_100k.toFixed(1)}–${g.max_rate_per_100k.toFixed(1)}`,
                accent: idx === 1 ? 'coral' : 'teal',
              }))}
            />
          </section>
        ) : null}

        {ageData ? (
          <section aria-labelledby="age-dist-heading" className="card">
            <h2 id="age-dist-heading" style={{ marginBottom: '0.75rem' }}>
              Age-Group Comparison (2019 Cirrhosis Rate)
            </h2>
            <HorizontalBarChart
              title={`Mean Death Rate by Age Group (${ageData.sex_filter})`}
              caption={`WHO ${ageData.indicator_code} (${ageData.year})`}
              unitLabel="per 100k"
              items={ageData.groups.map((a) => ({
                label: `${a.age_group} (${a.region})`,
                value: a.mean_rate_per_100k,
                sublabel: `Median ${a.median_rate_per_100k.toFixed(2)} across ${a.country_count} countries`,
                accent: 'navy',
              }))}
            />
            <p className={styles.mutedText} style={{ marginTop: '0.75rem' }}>
              <strong>Indicator boundary:</strong> {ageData.unavailable_note}
            </p>
          </section>
        ) : null}
      </div>

      {countriesData ? (
        <section aria-labelledby="countries-table-heading" className={styles.section}>
          <h2 id="countries-table-heading">
            Top Matching Countries ({countriesData.total_matching} matching filters)
          </h2>
          <div
            tabIndex={0}
            role="region"
            aria-labelledby="countries-table-caption"
            className="table-wrapper"
          >
            <table className="data-table">
              <caption id="countries-table-caption">
                {countriesData.indicator_title} ({countriesData.indicator_code}) alongside 2022 HBV
                absolute deaths (kept in a separate column)
              </caption>
              <thead>
                <tr>
                  <th scope="col">Country</th>
                  <th scope="col">ISO-3</th>
                  <th scope="col">WHO Region</th>
                  <th scope="col">2019 Cirrhosis Rate / 100k</th>
                  <th scope="col">2022 HBV Deaths (Count)</th>
                </tr>
              </thead>
              <tbody>
                {countriesData.records.map((row) => (
                  <tr key={`${row.country_code}-${row.sex}-${row.age_group}`}>
                    <th scope="row">{row.country_name}</th>
                    <td>
                      <code>{row.country_code}</code>
                    </td>
                    <td>{row.region}</td>
                    <td>{row.cirrhosis_rate_per_100k.toFixed(2)}</td>
                    <td>
                      {row.hbv_deaths_2022 !== null
                        ? row.hbv_deaths_2022.toLocaleString()
                        : 'Unavailable'}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      ) : null}

      {overview ? (
        <StatusAlert variant="info" title="Data Provenance &amp; Unavailable Indicators">
          <p>
            <strong>Source:</strong> {overview.source} ({overview.license_and_terms})
          </p>
          <ul className={styles.list} style={{ marginTop: '0.5rem' }}>
            {overview.unavailable_indicators.map((item) => (
              <li key={item}>{item}</li>
            ))}
          </ul>
        </StatusAlert>
      ) : null}
    </div>
  );
}
