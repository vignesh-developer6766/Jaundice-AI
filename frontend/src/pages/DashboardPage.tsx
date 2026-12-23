import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Activity,
  BarChart3,
  ClipboardPlus,
  Cpu,
  Database,
  FileCheck2,
  FlaskConical,
  Globe2,
  RefreshCw,
} from 'lucide-react';
import { DisclaimerBanner } from '../components/common/DisclaimerBanner';
import { PageHeader } from '../components/common/PageHeader';
import { StatCard } from '../components/common/StatCard';
import { ILPD_DATASET_FACTS, ILPD_FEATURES } from '../constants/ilpd';
import { useAssessment } from '../context/useAssessment';
import { fetchAnalyticsOverview } from '../services/analyticsApi';
import { getApiBaseUrlLabel, isApiConfigured } from '../services/predictionApi';
import { fetchModelMetrics } from '../services/researchApi';
import type { AnalyticsOverviewResponse, ModelMetricsResponse } from '../types/research';
import styles from './DashboardPage.module.css';

export function DashboardPage() {
  const {
    latestAssessment,
    latestResearchAssessment,
    sessionPredictionsCount,
    backendHealth,
    v1Health,
    isCheckingHealth,
    refreshHealth,
  } = useAssessment();

  const [metrics, setMetrics] = useState<ModelMetricsResponse | null>(null);
  const [whoOverview, setWhoOverview] = useState<AnalyticsOverviewResponse | null>(null);
  const [isLoadingExtras, setIsLoadingExtras] = useState<boolean>(isApiConfigured());

  const loadResearchSummaries = useCallback(async () => {
    if (!isApiConfigured()) return;
    setIsLoadingExtras(true);
    try {
      const [m, w] = await Promise.all([
        fetchModelMetrics().catch(() => null),
        fetchAnalyticsOverview().catch(() => null),
      ]);
      setMetrics(m);
      setWhoOverview(w);
    } finally {
      setIsLoadingExtras(false);
    }
  }, []);

  useEffect(() => {
    if (!isApiConfigured()) return;
    const controller = new AbortController();
    Promise.all([
      fetchModelMetrics(controller.signal).catch(() => null),
      fetchAnalyticsOverview(controller.signal).catch(() => null),
    ])
      .then(([m, w]) => {
        setMetrics(m);
        setWhoOverview(w);
        setIsLoadingExtras(false);
      })
      .catch(() => {
        setIsLoadingExtras(false);
      });
    return () => controller.abort();
  }, []);

  const activeVersion = v1Health?.model_version ?? metrics?.model_version ?? 'Unknown — artifacts unavailable';
  const loadedResearchCount = v1Health
    ? Object.values(v1Health.research_models_loaded).filter(Boolean).length
    : 0;

  const healthHeading = isCheckingHealth
    ? 'Checking FastAPI Backend...'
    : v1Health?.status === 'Healthy'
      ? `Healthy — ${loadedResearchCount}/5 Models + SHAP + WHO Ready`
      : backendHealth.state === 'healthy'
        ? 'Legacy Baseline API Ready'
        : backendHealth.state === 'model-unavailable'
          ? 'Backend Online — Model Unavailable'
          : backendHealth.state === 'unreachable' || backendHealth.state === 'error'
            ? 'Backend Unreachable'
            : 'API URL Not Configured';

  const latestResultLabel =
    latestResearchAssessment?.v1Response.class_label ??
    latestAssessment?.response.result ??
    null;

  return (
    <div className={styles.page}>
      <PageHeader
        eyebrow="Clinical Research Overview"
        title="Jaundice AI Research Dashboard"
        subtitle="System readiness, verified ILPD dataset parameters, model evaluation summary, and WHO mortality analytics snapshot."
        actions={
          <>
            <Link to="/assessment" className="btn btn-primary">
              <ClipboardPlus size={18} aria-hidden="true" />
              New Assessment
            </Link>
            <Link to="/analytics" className="btn btn-secondary">
              <Globe2 size={18} aria-hidden="true" />
              Global Analytics
            </Link>
          </>
        }
      />

      <DisclaimerBanner compact />

      <section aria-labelledby="dataset-metrics-heading" className={styles.section}>
        <h2 id="dataset-metrics-heading">Platform &amp; Dataset Metrics</h2>
        <div className={styles.statsGrid}>
          <StatCard
            label="ILPD Deduplicated Rows"
            value={`${ILPD_DATASET_FACTS.deduplicatedRows}`}
            detail={`${ILPD_DATASET_FACTS.rawRows} raw minus ${ILPD_DATASET_FACTS.duplicateRowsRemoved} duplicates (${ILPD_DATASET_FACTS.selector1AfterDedup} / ${ILPD_DATASET_FACTS.selector2AfterDedup})`}
            icon={<Database size={18} />}
          />
          <StatCard
            label="Active Model Version"
            value={activeVersion}
            detail={
              v1Health
                ? `${loadedResearchCount} research models + SHAP ${v1Health.shap_ready ? 'ready' : 'off'}`
                : `${ILPD_FEATURES.length} ILPD clinical inputs`
            }
            icon={<Cpu size={18} />}
          />
          <StatCard
            label="WHO Cirrhosis Countries"
            value={
              whoOverview
                ? `${whoOverview.total_cirrhosis_countries_2019}`
                : isLoadingExtras
                  ? '...'
                  : '—'
            }
            detail={
              whoOverview
                ? `2019 global mean ${whoOverview.cirrhosis_global_mean_both_sexes_all_ages_2019} / 100k`
                : 'WHO GHO SA_0000001457 public-health dataset'
            }
            icon={<Globe2 size={18} />}
          />
          <StatCard
            label="Session Assessments"
            value={`${sessionPredictionsCount}`}
            detail="In-memory count only — zero persistent lab storage"
            icon={<FlaskConical size={18} />}
          />
        </div>
      </section>

      <section aria-labelledby="session-status-heading" className={styles.twoCol}>
        <article className={`card ${styles.infoCard}`}>
          <div className={styles.cardHeader}>
            <Activity size={20} className={styles.cardIcon} aria-hidden="true" />
            <h2 id="session-status-heading">Active Session Prediction</h2>
          </div>
          {latestResultLabel ? (
            <div className={styles.statusBody}>
              <p className={styles.statusValue}>{latestResultLabel}</p>
              {latestResearchAssessment ? (
                <p className={styles.statusNote}>
                  Model: <code>{latestResearchAssessment.v1Response.model_key}</code> • Estimated
                  Selector-1 Probability:{' '}
                  <strong>
                    {(latestResearchAssessment.v1Response.class_1_probability * 100).toFixed(1)}%
                  </strong>
                </p>
              ) : (
                <p className={styles.statusNote}>
                  Submitted in active browser memory (not saved to any database).
                </p>
              )}
              <div style={{ display: 'flex', gap: '0.5rem', flexWrap: 'wrap' }}>
                <Link to="/results" className="btn btn-subtle">
                  <FileCheck2 size={16} aria-hidden="true" />
                  Inspect Full Result
                </Link>
                <Link to="/explainability" className="btn btn-subtle">
                  <BarChart3 size={16} aria-hidden="true" />
                  View SHAP Drivers
                </Link>
              </div>
            </div>
          ) : (
            <div className={styles.statusBody}>
              <p className={styles.statusEmpty}>No assessment submitted in this session</p>
              <p className={styles.statusNote}>
                Enter the 10 ILPD clinical inputs to compute an experimental classification and
                ExactExplainer SHAP profile.
              </p>
              <Link to="/assessment" className="btn btn-subtle">
                Go to Patient Assessment
              </Link>
            </div>
          )}
        </article>

        <article className={`card ${styles.infoCard}`}>
          <div className={styles.cardHeader}>
            <RefreshCw size={20} className={styles.cardIcon} aria-hidden="true" />
            <h2>Backend Integration Status</h2>
          </div>
          <div className={styles.statusBody}>
            <p className={styles.statusValue}>{healthHeading}</p>
            <p className={styles.statusNote}>
              Endpoint: <code>{getApiBaseUrlLabel()}</code>
            </p>
            <p className={styles.statusNote}>
              {v1Health
                ? `Analytics: ${v1Health.analytics_data_available ? 'Loaded (WHO GHO)' : 'Unavailable'} • Baseline RF: ${v1Health.baseline_model_loaded ? 'Loaded' : 'Missing'}`
                : backendHealth.message}
            </p>
            <button
              type="button"
              className="btn btn-secondary"
              onClick={() => {
                void refreshHealth();
                void loadResearchSummaries();
              }}
              disabled={isCheckingHealth || isLoadingExtras}
            >
              <RefreshCw size={16} aria-hidden="true" />
              {isCheckingHealth ? 'Checking...' : 'Refresh System Status'}
            </button>
          </div>
        </article>
      </section>

      {metrics ? (
        <section aria-labelledby="dash-eval-heading" className={styles.section}>
          <h2 id="dash-eval-heading">Held-Out Test Benchmark Snapshot (n = 114)</h2>
          <div
            tabIndex={0}
            role="region"
            aria-labelledby="dash-eval-caption"
            className="table-wrapper"
          >
            <table className="data-table">
              <caption id="dash-eval-caption">
                Verified Phase 7 test evaluation across Logistic Regression, Random Forest, XGBoost,
                and Hybrid Soft-Voting Ensemble
              </caption>
              <thead>
                <tr>
                  <th scope="col">Model</th>
                  <th scope="col">CV ROC-AUC</th>
                  <th scope="col">Test Accuracy</th>
                  <th scope="col">Precision</th>
                  <th scope="col">Recall</th>
                  <th scope="col">F1 Score</th>
                  <th scope="col">Test ROC-AUC</th>
                </tr>
              </thead>
              <tbody>
                {metrics.test_comparison.map((row) => (
                  <tr key={row.model_key}>
                    <th scope="row">{row.model_name}</th>
                    <td>{row.cv_roc_auc_mean.toFixed(4)}</td>
                    <td>{row.test_accuracy.toFixed(4)}</td>
                    <td>{row.test_precision.toFixed(4)}</td>
                    <td>{row.test_recall.toFixed(4)}</td>
                    <td>{row.test_f1.toFixed(4)}</td>
                    <td>{row.test_roc_auc.toFixed(4)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      ) : null}
    </div>
  );
}
