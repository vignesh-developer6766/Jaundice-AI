import { Link } from 'react-router-dom';
import {
  Activity,
  ClipboardList,
  ClipboardPlus,
  Database,
  FileCheck2,
  FlaskConical,
  Layers,
  RefreshCw,
} from 'lucide-react';
import { DisclaimerBanner } from '../components/common/DisclaimerBanner';
import { PageHeader } from '../components/common/PageHeader';
import { StatCard } from '../components/common/StatCard';
import { ILPD_DATASET_FACTS, ILPD_FEATURES } from '../constants/ilpd';
import { useAssessment } from '../context/useAssessment';
import { getApiBaseUrlLabel } from '../services/predictionApi';
import styles from './DashboardPage.module.css';

export function DashboardPage() {
  const { latestAssessment, backendHealth, isCheckingHealth, refreshHealth } =
    useAssessment();

  const healthHeading = isCheckingHealth
    ? 'Checking FastAPI Backend...'
    : backendHealth.state === 'healthy'
      ? 'Healthy & Model Loaded'
      : backendHealth.state === 'model-unavailable'
        ? 'Backend Online — Model Unavailable'
        : backendHealth.state === 'unreachable' || backendHealth.state === 'error'
          ? 'Backend Unreachable'
          : 'API URL Not Configured';

  return (
    <div className={styles.page}>
      <PageHeader
        eyebrow="Research Overview"
        title="ILPD Classification Dashboard"
        subtitle="Factual summary of the Indian Liver Patient Dataset, active session state, and API feature schema."
        actions={
          <>
            <Link to="/assessment" className="btn btn-primary">
              <ClipboardPlus size={18} aria-hidden="true" />
              New Assessment
            </Link>
            <Link to="/results" className="btn btn-secondary">
              <FileCheck2 size={18} aria-hidden="true" />
              View Results
            </Link>
          </>
        }
      />

      <DisclaimerBanner compact />

      <section aria-labelledby="dataset-metrics-heading" className={styles.section}>
        <h2 id="dataset-metrics-heading">Verified ILPD Dataset Metrics</h2>
        <div className={styles.statsGrid}>
          <StatCard
            label="Deduplicated Records"
            value={`${ILPD_DATASET_FACTS.deduplicatedRows}`}
            detail={`${ILPD_DATASET_FACTS.rawRows} raw records minus ${ILPD_DATASET_FACTS.duplicateRowsRemoved} exact duplicates`}
            icon={<Database size={18} />}
          />
          <StatCard
            label="Model Input Features"
            value={`${ILPD_FEATURES.length}`}
            detail="Age, Gender, and 8 numeric liver-panel values"
            icon={<FlaskConical size={18} />}
          />
          <StatCard
            label="Class Split (Selector 1 / 2)"
            value={`${ILPD_DATASET_FACTS.selector1AfterDedup} / ${ILPD_DATASET_FACTS.selector2AfterDedup}`}
            detail="Selector 1 (Liver Disease) vs Selector 2 (Non-Liver-Disease)"
            icon={<Layers size={18} />}
          />
          <StatCard
            label="Missing Values Imputed"
            value={`${ILPD_DATASET_FACTS.missingValuesCount}`}
            detail={`Found only in ${ILPD_DATASET_FACTS.missingValuesColumn} (median-imputed)`}
            icon={<ClipboardList size={18} />}
          />
        </div>
      </section>

      <section aria-labelledby="session-status-heading" className={styles.twoCol}>
        <article className={`card ${styles.infoCard}`}>
          <div className={styles.cardHeader}>
            <Activity size={20} className={styles.cardIcon} aria-hidden="true" />
            <h2 id="session-status-heading">Active Session State</h2>
          </div>
          {latestAssessment ? (
            <div className={styles.statusBody}>
              <p className={styles.statusValue}>{latestAssessment.response.result}</p>
              <p className={styles.statusNote}>
                Submitted in active browser memory (not saved to any database or storage).
              </p>
              <Link to="/results" className="btn btn-subtle">
                Inspect Full Classification Result
              </Link>
            </div>
          ) : (
            <div className={styles.statusBody}>
              <p className={styles.statusEmpty}>No assessment run in this session yet.</p>
              <p className={styles.statusNote}>
                Complete the 10-field assessment form to prepare a payload for the FastAPI ML
                service.
              </p>
              <Link to="/assessment" className="btn btn-subtle">
                Go to Patient Assessment Form
              </Link>
            </div>
          )}
        </article>

        <article className={`card ${styles.infoCard}`}>
          <div className={styles.cardHeader}>
            <FlaskConical size={20} className={styles.cardIcon} aria-hidden="true" />
            <h2>Backend Integration Status</h2>
          </div>
          <div className={styles.statusBody}>
            <p className={styles.statusValue}>{healthHeading}</p>
            <p className={styles.statusNote}>{backendHealth.message}</p>
            <p className={styles.statusNote}>
              API Target: <code>{getApiBaseUrlLabel()}</code>
            </p>
            <button
              type="button"
              className="btn btn-subtle"
              onClick={() => void refreshHealth()}
              disabled={isCheckingHealth}
            >
              <RefreshCw size={16} aria-hidden="true" />
              {isCheckingHealth ? 'Checking Health...' : 'Check API Health'}
            </button>
          </div>
        </article>
      </section>

      <section aria-labelledby="schema-table-heading" className={styles.section}>
        <h2 id="schema-table-heading">ILPD Input Feature Contract</h2>
        <div
          tabIndex={0}
          role="region"
          aria-labelledby="ilpd-contract-caption"
          className="table-wrapper"
        >
          <table className="data-table">
            <caption id="ilpd-contract-caption">
              Required 10 ILPD parameters mapped to FastAPI PatientData schema
            </caption>
            <thead>
              <tr>
                <th scope="col">Laboratory Parameter</th>
                <th scope="col">Dataset Column</th>
                <th scope="col">FastAPI Field</th>
                <th scope="col">Unit / Type</th>
              </tr>
            </thead>
            <tbody>
              {ILPD_FEATURES.map((feature) => (
                <tr key={feature.formKey}>
                  <th scope="row">{feature.label}</th>
                  <td>
                    <code>{feature.datasetColumn}</code>
                  </td>
                  <td>
                    <code>{feature.formKey}</code>
                  </td>
                  <td>{feature.unit}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}
