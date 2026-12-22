import { useEffect, useState } from 'react';
import { Activity, BookOpen, Database, RefreshCw, ShieldAlert, ShieldCheck } from 'lucide-react';
import { Link } from 'react-router-dom';
import { DisclaimerBanner } from '../components/common/DisclaimerBanner';
import { PageHeader } from '../components/common/PageHeader';
import { StatusAlert } from '../components/common/StatusAlert';
import { useAssessment } from '../context/useAssessment';
import { fetchAdminOverview } from '../services/assistantApi';
import { getApiBaseUrlLabel, isApiConfigured } from '../services/predictionApi';
import { fetchModelStatus } from '../services/researchApi';
import type { AdminOverviewResponse, ModelStatusResponse } from '../types/research';
import styles from './ResearchPages.module.css';

export function SettingsPage() {
  const {
    backendHealth,
    v1Health,
    isCheckingHealth,
    refreshHealth,
    authToken,
    authUser,
  } = useAssessment();

  const [modelStatus, setModelStatus] = useState<ModelStatusResponse | null>(null);
  const [adminOverview, setAdminOverview] = useState<AdminOverviewResponse | null>(null);

  useEffect(() => {
    if (!isApiConfigured()) return;
    const controller = new AbortController();
    fetchModelStatus(controller.signal)
      .then((res) => setModelStatus(res))
      .catch(() => setModelStatus(null));

    if (authToken && authUser?.role === 'admin') {
      fetchAdminOverview(authToken, controller.signal)
        .then((res) => setAdminOverview(res))
        .catch(() => setAdminOverview(null));
    }
    return () => controller.abort();
  }, [authToken, authUser]);

  const handleRefreshAll = async () => {
    await refreshHealth();
    if (!isApiConfigured()) return;
    fetchModelStatus()
      .then((res) => setModelStatus(res))
      .catch(() => null);
    if (authToken && authUser?.role === 'admin') {
      fetchAdminOverview(authToken)
        .then((res) => setAdminOverview(res))
        .catch(() => null);
    }
  };

  return (
    <div className={styles.page}>
      <PageHeader
        eyebrow="System, Monitoring &amp; Governance"
        title="Platform Settings, Monitoring &amp; Admin"
        subtitle="Inspect live FastAPI model monitoring counters, database readiness, security session scope, and research documentation."
        actions={
          <button
            type="button"
            className="btn btn-secondary"
            onClick={() => void handleRefreshAll()}
            disabled={isCheckingHealth}
          >
            <RefreshCw size={16} aria-hidden="true" />
            {isCheckingHealth ? 'Checking...' : 'Refresh Telemetry'}
          </button>
        }
      />

      <DisclaimerBanner compact />

      <div className={styles.twoCol}>
        <section className="card" aria-labelledby="env-diag-heading">
          <h2
            id="env-diag-heading"
            style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginBottom: '0.75rem' }}
          >
            <Activity size={19} color="var(--color-teal-primary)" aria-hidden="true" />
            Live Model Monitoring &amp; Runtime Status
          </h2>
          <ul className={styles.list}>
            <li>
              <strong>Configured API Base URL:</strong> <code>{getApiBaseUrlLabel()}</code>
            </li>
            <li>
              <strong>Unified API Status:</strong>{' '}
              <code>{v1Health?.status ?? backendHealth.state}</code>
            </li>
            <li>
              <strong>Loaded Model Version:</strong>{' '}
              <code>{modelStatus?.active_model_version ?? v1Health?.model_version ?? '2.0.0-hybrid-research'}</code>
            </li>
            <li>
              <strong>Runtime Predictions / Errors / Avg Latency:</strong>{' '}
              <code>
                {modelStatus && typeof modelStatus.total_predictions === 'number'
                  ? `${modelStatus.total_predictions} preds • ${modelStatus.total_errors ?? 0} errs • ${Number(modelStatus.avg_response_time_ms ?? 0).toFixed(1)} ms`
                  : 'Connect FastAPI for live telemetry'}
              </code>
            </li>
            <li>
              <strong>Database Connected / Model Registry Rows:</strong>{' '}
              <code>
                {modelStatus
                  ? `${String(modelStatus.database_connected)} • ${modelStatus.registered_model_rows} registered`
                  : 'Unknown'}
              </code>
            </li>
            <li>
              <strong>Session Account:</strong>{' '}
              <code>
                {authUser ? `${authUser.full_name} (${authUser.role})` : 'Research Guest (Anonymous Memory)'}
              </code>
            </li>
          </ul>
          {modelStatus ? (
            <p className={styles.mutedText} style={{ marginTop: '0.65rem' }}>
              {modelStatus.drift_monitoring_status}
            </p>
          ) : null}
        </section>

        <section className="card" aria-labelledby="gov-links-heading">
          <h2 id="gov-links-heading" style={{ marginBottom: '0.75rem' }}>
            Dataset, Research &amp; Privacy Pages
          </h2>
          <div style={{ display: 'grid', gap: '0.65rem' }}>
            <Link to="/history" className="btn btn-subtle">
              <ShieldCheck size={17} aria-hidden="true" />
              Account Login &amp; Coded Patient History
            </Link>
            <Link to="/dataset" className="btn btn-subtle">
              <Database size={17} aria-hidden="true" />
              Dataset Information (ILPD &amp; WHO GHO)
            </Link>
            <Link to="/about" className="btn btn-subtle">
              <BookOpen size={17} aria-hidden="true" />
              About Research Study &amp; Scope Limits
            </Link>
            <Link to="/disclaimer" className="btn btn-subtle">
              <ShieldAlert size={17} aria-hidden="true" />
              Scientific Disclaimer &amp; Zero-Storage Privacy Policy
            </Link>
          </div>
        </section>
      </div>

      <section className="card" aria-labelledby="admin-audit-heading">
        <h2 id="admin-audit-heading" style={{ marginBottom: '0.5rem' }}>
          Admin System Audit &amp; Table Counts (RBAC Protected)
        </h2>
        {adminOverview ? (
          <div className={styles.section}>
            <p className={styles.mutedText}>
              Signed in as admin <code>{adminOverview.admin_email}</code> • Database connected:{' '}
              <code>{String(adminOverview.database_connected)}</code>
            </p>
            <div className={styles.chipRow}>
              {Object.entries(adminOverview.table_counts).map(([tbl, count]) => (
                <span key={tbl} className={styles.chipButton}>
                  {tbl}: {count}
                </span>
              ))}
            </div>
          </div>
        ) : (
          <StatusAlert variant="info" title="Admin Role Required">
            <p>
              Table counts and security audit logs (`/api/v1/admin/overview`) are restricted via
              JWT RBAC to accounts with the <code>admin</code> role.
            </p>
          </StatusAlert>
        )}
      </section>
    </div>
  );
}
