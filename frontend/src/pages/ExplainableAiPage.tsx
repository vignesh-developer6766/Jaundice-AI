import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { BarChart3, ClipboardPlus, RefreshCw } from 'lucide-react';
import { HorizontalBarChart } from '../components/analytics/HorizontalBarChart';
import { DisclaimerBanner } from '../components/common/DisclaimerBanner';
import { PageHeader } from '../components/common/PageHeader';
import { StatCard } from '../components/common/StatCard';
import { StatusAlert } from '../components/common/StatusAlert';
import { ShapWaterfallChart } from '../components/explainability/ShapWaterfallChart';
import { useAssessment } from '../context/useAssessment';
import type { ApiClientError } from '../services/api';
import { isApiConfigured } from '../services/predictionApi';
import { fetchGlobalShapSummary } from '../services/researchApi';
import type { V1GlobalExplainResponse } from '../types/research';
import styles from './ResearchPages.module.css';

export function ExplainableAiPage() {
  const { latestResearchAssessment } = useAssessment();
  const [globalShap, setGlobalShap] = useState<V1GlobalExplainResponse | null>(null);
  const [loading, setLoading] = useState<boolean>(isApiConfigured());
  const [errorMsg, setErrorMsg] = useState<string | null>(() =>
    isApiConfigured()
      ? null
      : 'VITE_API_BASE_URL is not configured. Connect the FastAPI backend to load live SHAP metrics.'
  );

  const loadGlobal = useCallback(async () => {
    if (!isApiConfigured()) {
      setErrorMsg('VITE_API_BASE_URL is not configured. Connect the FastAPI backend to load live SHAP metrics.');
      return;
    }
    setLoading(true);
    setErrorMsg(null);
    try {
      const data = await fetchGlobalShapSummary();
      setGlobalShap(data);
    } catch (err) {
      const apiErr = err as ApiClientError;
      setErrorMsg(apiErr.message ?? 'Unable to load global SHAP summary.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (!isApiConfigured()) return;
    const controller = new AbortController();
    fetchGlobalShapSummary(controller.signal)
      .then((data) => {
        setGlobalShap(data);
        setErrorMsg(null);
        setLoading(false);
      })
      .catch((err) => {
        if (err instanceof DOMException && err.name === 'AbortError') return;
        const apiErr = err as ApiClientError;
        setErrorMsg(apiErr.message ?? 'Unable to load global SHAP summary.');
        setLoading(false);
      });
    return () => controller.abort();
  }, []);

  const activeShap = latestResearchAssessment?.shapResponse ?? null;

  return (
    <div className={styles.page}>
      <PageHeader
        eyebrow="Module B — Explainable AI"
        title="SHAP Explainability Studio"
        subtitle="Global mean |SHAP| feature importance across the held-out ILPD test set and individual ExactExplainer probability attributions."
        actions={
          <Link to="/assessment" className="btn btn-primary">
            <ClipboardPlus size={18} aria-hidden="true" />
            Compute Patient Explanation
          </Link>
        }
      />

      <DisclaimerBanner compact />

      {errorMsg ? (
        <StatusAlert variant="error" title="Explainability Backend Unavailable">
          <p>{errorMsg}</p>
          <div style={{ marginTop: '0.5rem' }}>
            <button
              type="button"
              className="btn btn-secondary"
              onClick={() => void loadGlobal()}
              disabled={loading}
            >
              <RefreshCw size={16} aria-hidden="true" />
              {loading ? 'Retrying...' : 'Retry Global SHAP'}
            </button>
          </div>
        </StatusAlert>
      ) : null}

      {globalShap ? (
        <>
          <section aria-labelledby="shap-overview-cards" className={styles.section}>
            <h2 id="shap-overview-cards" className="visually-hidden">
              SHAP Explainer Verification Metrics
            </h2>
            <div className={styles.statsGrid}>
              <StatCard
                label="Baseline Probability"
                value={globalShap.base_value.toFixed(4)}
                detail={`${globalShap.background_samples} training background samples`}
                icon={<BarChart3 size={18} />}
              />
              <StatCard
                label="Evaluated Test Rows"
                value={`${globalShap.evaluated_samples}`}
                detail="Untouched stratified ILPD 20% test split"
                icon={<BarChart3 size={18} />}
              />
              <StatCard
                label="Max Additivity Error"
                value={globalShap.max_additivity_error.toExponential(2)}
                detail="Verified |f(x) - (base + sum(SHAP))|"
                icon={<BarChart3 size={18} />}
              />
              <StatCard
                label="Top Global Driver"
                value={globalShap.global_feature_importance[0]?.feature ?? 'N/A'}
                detail={`mean |SHAP| = ${globalShap.global_feature_importance[0]?.mean_abs_shap.toFixed(4) ?? '0'}`}
                icon={<BarChart3 size={18} />}
              />
            </div>
          </section>

          <section aria-labelledby="global-shap-heading" className="card">
            <h2 id="global-shap-heading" style={{ marginBottom: '0.75rem' }}>
              Global Mean |SHAP| Feature Importance (Hybrid Ensemble)
            </h2>
            <HorizontalBarChart
              title="10 ILPD Input Features Ranked by Mean Absolute Shapley Impact"
              caption={globalShap.explainer_method}
              items={globalShap.global_feature_importance.map((row) => ({
                label: `#${row.rank} ${row.feature}`,
                value: row.mean_abs_shap,
                sublabel: `Mean signed: ${row.mean_signed_shap >= 0 ? '+' : ''}${row.mean_signed_shap.toFixed(4)}`,
                accent: 'teal',
              }))}
              decimals={4}
            />
          </section>
        </>
      ) : loading ? (
        <div className="card" role="status">
          Loading global SHAP feature importance from FastAPI...
        </div>
      ) : null}

      <section aria-labelledby="individual-shap-heading" className="card">
        <h2 id="individual-shap-heading" style={{ marginBottom: '0.75rem' }}>
          Individual Patient SHAP Attribution
        </h2>
        {activeShap ? (
          <div className={styles.section}>
            <ShapWaterfallChart
              contributions={activeShap.feature_contributions}
              baseValue={activeShap.base_value}
              class1Probability={activeShap.class_1_probability}
            />

            <div className={styles.twoCol}>
              <div>
                <h3>Positive Drivers (Increased Selector-1 Probability)</h3>
                <ul className={styles.list}>
                  {activeShap.positive_contributions.length > 0 ? (
                    activeShap.positive_contributions.map((c) => (
                      <li key={c.feature}>
                        <strong>{c.feature}</strong> (<code>{c.value}</code>):{' '}
                        <code>+{c.shap_value.toFixed(4)}</code>
                      </li>
                    ))
                  ) : (
                    <li>No features pushed probability above baseline.</li>
                  )}
                </ul>
              </div>
              <div>
                <h3>Negative Drivers (Decreased Selector-1 Probability)</h3>
                <ul className={styles.list}>
                  {activeShap.negative_contributions.length > 0 ? (
                    activeShap.negative_contributions.map((c) => (
                      <li key={c.feature}>
                        <strong>{c.feature}</strong> (<code>{c.value}</code>):{' '}
                        <code>{c.shap_value.toFixed(4)}</code>
                      </li>
                    ))
                  ) : (
                    <li>No features pushed probability below baseline.</li>
                  )}
                </ul>
              </div>
            </div>

            <p className={styles.mutedText}>
              Additivity check: base (<code>{activeShap.base_value.toFixed(6)}</code>) + Σ SHAP ={' '}
              <code>{activeShap.reconstructed_probability.toFixed(6)}</code> vs model probability{' '}
              <code>{activeShap.class_1_probability.toFixed(6)}</code> (error{' '}
              <code>{activeShap.additivity_error.toExponential(2)}</code>). {activeShap.disclaimer}
            </p>
          </div>
        ) : (
          <StatusAlert variant="info" title="No Individual Assessment Selected">
            <p>
              Submit a 10-feature form on the{' '}
              <Link to="/assessment">Patient Assessment</Link> page to generate a live individual
              ExactExplainer breakdown.
            </p>
          </StatusAlert>
        )}
      </section>
    </div>
  );
}
