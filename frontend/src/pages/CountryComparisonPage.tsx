import { useCallback, useEffect, useState } from 'react';
import { GitCompareArrows, RefreshCw } from 'lucide-react';
import { HorizontalBarChart } from '../components/analytics/HorizontalBarChart';
import { DisclaimerBanner } from '../components/common/DisclaimerBanner';
import { PageHeader } from '../components/common/PageHeader';
import { StatusAlert } from '../components/common/StatusAlert';
import { fetchCountryComparison } from '../services/analyticsApi';
import type { ApiClientError } from '../services/api';
import { isApiConfigured } from '../services/predictionApi';
import type { CountryComparisonResponse } from '../types/research';
import styles from './ResearchPages.module.css';

const PRESET_COUNTRIES = [
  'IND',
  'USA',
  'CHN',
  'BRA',
  'EGY',
  'GBR',
  'JPN',
  'NGA',
  'DEU',
  'ISL',
];

export function CountryComparisonPage() {
  const [selectedCodes, setSelectedCodes] = useState<string[]>(['IND', 'USA', 'CHN', 'BRA', 'EGY']);
  const [customCodesInput, setCustomCodesInput] = useState('IND, USA, CHN, BRA, EGY');
  const [ageGroup, setAgeGroup] = useState<'All ages' | '15+ years'>('All ages');
  const [data, setData] = useState<CountryComparisonResponse | null>(null);
  const [loading, setLoading] = useState<boolean>(isApiConfigured());
  const [errorMsg, setErrorMsg] = useState<string | null>(() =>
    isApiConfigured()
      ? null
      : 'VITE_API_BASE_URL is not configured. Connect the FastAPI service to compare countries.'
  );

  const loadComparison = useCallback(
    async (codes: string[], age: 'All ages' | '15+ years') => {
      if (!isApiConfigured()) {
        setErrorMsg(
          'VITE_API_BASE_URL is not configured. Connect the FastAPI service to compare countries.'
        );
        return;
      }
      setLoading(true);
      setErrorMsg(null);
      try {
        const res = await fetchCountryComparison(codes, age);
        setData(res);
      } catch (err) {
        const apiErr = err as ApiClientError;
        setErrorMsg(apiErr.message ?? 'Unable to compare requested countries.');
      } finally {
        setLoading(false);
      }
    },
    []
  );

  useEffect(() => {
    if (!isApiConfigured()) return;
    const controller = new AbortController();
    fetchCountryComparison(selectedCodes, ageGroup, controller.signal)
      .then((res) => {
        setData(res);
        setErrorMsg(null);
        setLoading(false);
      })
      .catch((err) => {
        if (err instanceof DOMException && err.name === 'AbortError') return;
        const apiErr = err as ApiClientError;
        setErrorMsg(apiErr.message ?? 'Unable to compare requested countries.');
        setLoading(false);
      });
    return () => controller.abort();
  }, [selectedCodes, ageGroup]);

  const togglePreset = (code: string) => {
    setSelectedCodes((prev) => {
      const exists = prev.includes(code);
      const next = exists
        ? prev.length > 1
          ? prev.filter((item) => item !== code)
          : prev
        : [...prev, code];
      setCustomCodesInput(next.join(', '));
      return next;
    });
  };

  const applyCustomList = () => {
    const parsed = customCodesInput
      .split(',')
      .map((s) => s.trim().toUpperCase())
      .filter(Boolean);
    if (parsed.length > 0) {
      setSelectedCodes(parsed);
    }
  };

  return (
    <div className={styles.page}>
      <PageHeader
        eyebrow="Module C — Cross-National Comparison"
        title="Country Mortality Comparison"
        subtitle="Compare WHO liver cirrhosis rates (2019), chronic HBV death counts (2022), and latest hepatitis death rates side-by-side."
      />

      <DisclaimerBanner compact />

      <section aria-labelledby="compare-controls-heading" className="card">
        <h2 id="compare-controls-heading" style={{ marginBottom: '0.75rem' }}>
          Select ISO-3 Countries
        </h2>
        <div className={styles.section}>
          <div className={styles.chipRow} role="group" aria-label="Quick country presets">
            {PRESET_COUNTRIES.map((code) => {
              const active = selectedCodes.includes(code);
              return (
                <button
                  key={code}
                  type="button"
                  aria-pressed={active}
                  onClick={() => togglePreset(code)}
                  className={`${styles.chipButton} ${active ? styles.chipButtonActive : ''}`}
                >
                  {code}
                </button>
              );
            })}
          </div>

          <div className={styles.filterBar}>
            <div className={styles.filterField}>
              <label htmlFor="iso-codes-input" className={styles.filterLabel}>
                ISO-3 Country List (comma-separated)
              </label>
              <input
                id="iso-codes-input"
                type="text"
                className={styles.controlInput}
                value={customCodesInput}
                onChange={(e) => setCustomCodesInput(e.target.value)}
              />
            </div>

            <div className={styles.filterField}>
              <label htmlFor="compare-age-group" className={styles.filterLabel}>
                Cirrhosis Age Group
              </label>
              <select
                id="compare-age-group"
                className={styles.controlInput}
                value={ageGroup}
                onChange={(e) => setAgeGroup(e.target.value as 'All ages' | '15+ years')}
              >
                <option value="All ages">All ages</option>
                <option value="15+ years">15+ years</option>
              </select>
            </div>

            <button
              type="button"
              className="btn btn-primary"
              onClick={applyCustomList}
              disabled={loading}
            >
              <GitCompareArrows size={17} aria-hidden="true" />
              {loading ? 'Comparing...' : 'Apply Comparison'}
            </button>

            <button
              type="button"
              className="btn btn-secondary"
              onClick={() => void loadComparison(selectedCodes, ageGroup)}
              disabled={loading}
            >
              <RefreshCw size={16} aria-hidden="true" />
              Refresh
            </button>
          </div>
        </div>
      </section>

      {errorMsg ? (
        <StatusAlert variant="error" title="Country Comparison Request Failed">
          <p>{errorMsg}</p>
        </StatusAlert>
      ) : null}

      {data ? (
        <>
          {data.missing_countries.length > 0 ? (
            <StatusAlert variant="info" title="Unmatched ISO-3 Codes Ignored">
              <p>
                No WHO records were found for:{' '}
                <code>{data.missing_countries.join(', ')}</code>.
              </p>
            </StatusAlert>
          ) : null}

          <div className={styles.twoCol}>
            <section className="card" aria-labelledby="compare-cirrhosis-chart">
              <h2 id="compare-cirrhosis-chart" style={{ marginBottom: '0.75rem' }}>
                2019 Cirrhosis Rate (Both Sexes)
              </h2>
              <HorizontalBarChart
                title={`Age-Standardized Cirrhosis Rate (${data.age_group_filter})`}
                caption={data.cirrhosis_indicator}
                unitLabel="per 100k"
                items={data.countries
                  .filter((c) => c.cirrhosis_rate_both_sexes_2019_per_100k !== null)
                  .map((c) => ({
                    label: `${c.country_name} (${c.country_code})`,
                    value: c.cirrhosis_rate_both_sexes_2019_per_100k ?? 0,
                    sublabel: `Male ${c.cirrhosis_rate_male_2019_per_100k ?? '—'} • Female ${c.cirrhosis_rate_female_2019_per_100k ?? '—'}`,
                    accent: 'teal',
                  }))}
              />
            </section>

            <section className="card" aria-labelledby="compare-hbv-chart">
              <h2 id="compare-hbv-chart" style={{ marginBottom: '0.75rem' }}>
                2022 Chronic HBV Absolute Deaths
              </h2>
              <HorizontalBarChart
                title="Reported Chronic Hepatitis B Deaths (2022 Count)"
                caption={data.hbv_indicator}
                unitLabel="deaths"
                items={data.countries
                  .filter((c) => c.hbv_deaths_2022_count !== null)
                  .map((c) => ({
                    label: `${c.country_name} (${c.country_code})`,
                    value: c.hbv_deaths_2022_count ?? 0,
                    sublabel: c.region,
                    accent: 'navy',
                  }))}
                decimals={0}
              />
            </section>
          </div>

          <section aria-labelledby="compare-table-heading" className={styles.section}>
            <h2 id="compare-table-heading">Side-by-Side Indicator Matrix</h2>
            <div
              tabIndex={0}
              role="region"
              aria-labelledby="compare-table-caption"
              className="table-wrapper"
            >
              <table className="data-table">
                <caption id="compare-table-caption">
                  Distinct WHO GHO indicators displayed in separate columns to prevent mixing
                  rates and absolute counts
                </caption>
                <thead>
                  <tr>
                    <th scope="col">Country</th>
                    <th scope="col">Region</th>
                    <th scope="col">Cirrhosis Both / 100k</th>
                    <th scope="col">Cirrhosis Male / 100k</th>
                    <th scope="col">Cirrhosis Female / 100k</th>
                    <th scope="col">2022 HBV Deaths</th>
                    <th scope="col">Latest Hepatitis / 100k</th>
                  </tr>
                </thead>
                <tbody>
                  {data.countries.map((c) => (
                    <tr key={c.country_code}>
                      <th scope="row">
                        {c.country_name} (<code>{c.country_code}</code>)
                      </th>
                      <td>{c.region}</td>
                      <td>
                        {c.cirrhosis_rate_both_sexes_2019_per_100k !== null
                          ? c.cirrhosis_rate_both_sexes_2019_per_100k.toFixed(2)
                          : 'Unavailable'}
                      </td>
                      <td>
                        {c.cirrhosis_rate_male_2019_per_100k !== null
                          ? c.cirrhosis_rate_male_2019_per_100k.toFixed(2)
                          : 'Unavailable'}
                      </td>
                      <td>
                        {c.cirrhosis_rate_female_2019_per_100k !== null
                          ? c.cirrhosis_rate_female_2019_per_100k.toFixed(2)
                          : 'Unavailable'}
                      </td>
                      <td>
                        {c.hbv_deaths_2022_count !== null
                          ? c.hbv_deaths_2022_count.toLocaleString()
                          : 'Unavailable'}
                      </td>
                      <td>
                        {c.latest_hepatitis_rate_per_100k !== null
                          ? `${c.latest_hepatitis_rate_per_100k.toFixed(2)} (${c.latest_hepatitis_year})`
                          : 'Unavailable'}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
        </>
      ) : null}
    </div>
  );
}
