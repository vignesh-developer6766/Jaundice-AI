import { useEffect, useState } from 'react';
import { Cpu, GitBranch, Layers, ShieldAlert } from 'lucide-react';
import { HorizontalBarChart } from '../components/analytics/HorizontalBarChart';
import { DisclaimerBanner } from '../components/common/DisclaimerBanner';
import { PageHeader } from '../components/common/PageHeader';
import { StatusAlert } from '../components/common/StatusAlert';
import { isApiConfigured } from '../services/predictionApi';
import { fetchModelMetrics } from '../services/researchApi';
import type { ModelMetricsResponse } from '../types/research';
import styles from './InfoPage.module.css';

export function ModelPage() {
  const [metrics, setMetrics] = useState<ModelMetricsResponse | null>(null);
  const [loadError, setLoadError] = useState<string | null>(null);

  useEffect(() => {
    if (!isApiConfigured()) {
      return;
    }
    const controller = new AbortController();
    fetchModelMetrics(controller.signal)
      .then((res) => setMetrics(res))
      .catch((err) => {
        if (err instanceof DOMException && err.name === 'AbortError') return;
        setLoadError('Live Phase 7 model metrics could not be fetched from FastAPI.');
      });
    return () => controller.abort();
  }, []);

  return (
    <div className={styles.page}>
      <PageHeader
        eyebrow="Model Architecture &amp; Benchmarks"
        title="Model Performance &amp; Hybrid Ensemble"
        subtitle="Leakage-free fold-wise SMOTE training across Logistic Regression, Random Forest, XGBoost, and a CV ROC-AUC weighted Soft-Voting Ensemble."
      />

      <DisclaimerBanner compact />

      <div className={styles.gridTwo}>
        <article className={`card ${styles.cardBlock}`}>
          <div className={styles.cardTitleRow}>
            <Layers size={20} className={styles.icon} aria-hidden="true" />
            <h2>Preprocessing &amp; Leak-Free Training</h2>
          </div>
          <p className={styles.bodyText}>
            Every pipeline shares a reproducible <code>ColumnTransformer</code> fit exclusively on
            the stratified 80% training split (<code>456</code> rows), with SMOTE applied inside
            each CV training fold via <code>imblearn.pipeline.Pipeline</code>:
          </p>
          <ul className={styles.list}>
            <li>
              <strong>Numeric branch (9 features):</strong>{' '}
              <code>SimpleImputer(strategy=&quot;median&quot;)</code> →{' '}
              <code>StandardScaler()</code>.
            </li>
            <li>
              <strong>Categorical branch (Gender):</strong>{' '}
              <code>SimpleImputer(strategy=&quot;most_frequent&quot;)</code> →{' '}
              <code>OneHotEncoder(handle_unknown=&quot;ignore&quot;, sparse_output=False)</code>.
            </li>
            <li>
              <strong>No test leakage:</strong> The <code>114</code> held-out test records remain
              untouched until final one-time evaluation.
            </li>
          </ul>
        </article>

        <article className={`card ${styles.cardBlock}`}>
          <div className={styles.cardTitleRow}>
            <Cpu size={20} className={styles.icon} aria-hidden="true" />
            <h2>Hybrid Soft-Voting Weights</h2>
          </div>
          <p className={styles.bodyText}>
            Weights are computed directly from 5-fold stratified cross-validation ROC-AUC on{' '}
            <code>X_train</code> rather than blindly copied from paper tables:
          </p>
          <ul className={styles.list}>
            <li>
              <strong>Logistic Regression:</strong>{' '}
              <code>{metrics ? metrics.ensemble_weights.logistic_regression.toFixed(4) : '0.3360'}</code>{' '}
              (rounds to 0.34)
            </li>
            <li>
              <strong>Random Forest:</strong>{' '}
              <code>{metrics ? metrics.ensemble_weights.random_forest.toFixed(4) : '0.3325'}</code>{' '}
              (rounds to 0.33)
            </li>
            <li>
              <strong>XGBoost:</strong>{' '}
              <code>{metrics ? metrics.ensemble_weights.xgboost.toFixed(4) : '0.3315'}</code>{' '}
              (rounds to 0.33)
            </li>
          </ul>
        </article>
      </div>

      {loadError ? (
        <StatusAlert variant="info" title="Live Metrics Endpoint Unavailable">
          <p>{loadError}</p>
        </StatusAlert>
      ) : null}

      {metrics ? (
        <>
          <section aria-labelledby="roc-chart-heading" className="card">
            <h2 id="roc-chart-heading" style={{ marginBottom: '0.75rem' }}>
              Held-Out Test ROC-AUC Comparison (n = 114)
            </h2>
            <HorizontalBarChart
              title="Test ROC-AUC Across All Four Trained Pipelines"
              caption={`Model Version ${metrics.model_version} • Positive class: Selector 1 (81 positive / 33 negative)`}
              items={metrics.test_comparison.map((row, idx) => ({
                label: row.model_name,
                value: row.test_roc_auc,
                sublabel: `Accuracy ${row.test_accuracy.toFixed(4)} • F1 ${row.test_f1.toFixed(4)} • CV ROC-AUC ${row.cv_roc_auc_mean.toFixed(4)}`,
                accent: idx === 3 ? 'navy' : 'teal',
              }))}
              maxOverride={1}
              decimals={4}
            />
          </section>

          <section aria-labelledby="live-metrics-heading" className={styles.section}>
            <h2 id="live-metrics-heading">Verified Evaluation Matrix (n = 114 Test Rows)</h2>
            <div
              tabIndex={0}
              role="region"
              aria-labelledby="live-metrics-caption"
              className="table-wrapper"
            >
              <table className="data-table">
                <caption id="live-metrics-caption">
                  Live metrics loaded from model_metadata.json via GET /api/v1/models/metrics
                </caption>
                <thead>
                  <tr>
                    <th scope="col">Model</th>
                    <th scope="col">CV ROC-AUC</th>
                    <th scope="col">Accuracy</th>
                    <th scope="col">Precision</th>
                    <th scope="col">Recall</th>
                    <th scope="col">F1</th>
                    <th scope="col">ROC-AUC</th>
                    <th scope="col">Confusion (TP/TN/FP/FN)</th>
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
                      <td>
                        <code>
                          {row.TP}/{row.TN}/{row.FP}/{row.FN}
                        </code>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
        </>
      ) : null}

      <section aria-labelledby="discrepancy-heading" className={styles.section}>
        <h2 id="discrepancy-heading">Scientific Integrity: Paper Confusion-Matrix Audit</h2>
        <StatusAlert variant="info" title="Why Our App Does Not Copy 92.00% Paper Figures">
          <p>
            <GitBranch
              size={16}
              style={{ verticalAlign: 'text-bottom', marginRight: '0.35rem' }}
              aria-hidden="true"
            />
            {metrics?.paper_discrepancy_audit?.note ??
              'The reference paper reported 92.00% accuracy, 92.00% precision, 91.80% recall, and 91.90% F1 alongside confusion matrix counts TP=64, TN=22, FP=11, FN=17 (n=114). Computing those formulas directly on those confusion-matrix counts yields 75.44% accuracy, 85.33% precision, 79.01% recall, and 82.05% F1. We display only our reproduced metrics.'}
          </p>
        </StatusAlert>
      </section>

      <StatusAlert variant="info" title="Preserved Legacy Baseline">
        <p>
          <ShieldAlert
            size={16}
            style={{ verticalAlign: 'text-bottom', marginRight: '0.35rem' }}
            aria-hidden="true"
          />
          The original baseline artifact <code>models/liver_disease_pipeline.pkl</code> and legacy{' '}
          <code>POST /predict</code> route remain preserved untouched for backward compatibility.
        </p>
      </StatusAlert>
    </div>
  );
}
