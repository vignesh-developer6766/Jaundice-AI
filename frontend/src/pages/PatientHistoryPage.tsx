import { useCallback, useEffect, useState } from 'react';
import type { FormEvent } from 'react';
import {
  Download,
  History,
  LogOut,
  PlusCircle,
  Search,
  UserCheck,
} from 'lucide-react';
import { Link } from 'react-router-dom';
import { DisclaimerBanner } from '../components/common/DisclaimerBanner';
import { PageHeader } from '../components/common/PageHeader';
import { StatusAlert } from '../components/common/StatusAlert';
import { useAssessment } from '../context/useAssessment';
import type { ApiClientError } from '../services/api';
import { loginUser, registerUser } from '../services/authApi';
import {
  createPatient,
  fetchPatientCsvText,
  fetchPatientHistory,
  listPatients,
} from '../services/patientsApi';
import { isApiConfigured } from '../services/predictionApi';
import type { PatientHistoryResponse, PatientSummary } from '../types/research';
import styles from './ResearchPages.module.css';

export function PatientHistoryPage() {
  const { authToken, authUser, setAuthSession, clearAuthSession } = useAssessment();

  // Auth form states
  const [authMode, setAuthMode] = useState<'login' | 'register'>('login');
  const [email, setEmail] = useState('');
  const [fullName, setFullName] = useState('');
  const [password, setPassword] = useState('');
  const [role, setRole] = useState<'researcher' | 'clinician'>('researcher');
  const [authError, setAuthError] = useState<string | null>(null);
  const [authBusy, setAuthBusy] = useState(false);

  // Patient directory & selected history states
  const [patients, setPatients] = useState<PatientSummary[]>([]);
  const [searchTerm, setSearchTerm] = useState('');
  const [selectedPatientId, setSelectedPatientId] = useState<number | null>(null);
  const [historyData, setHistoryData] = useState<PatientHistoryResponse | null>(null);
  const [dataError, setDataError] = useState<string | null>(null);
  const [loadingPatients, setLoadingPatients] = useState(false);

  // New coded patient profile inputs
  const [newCode, setNewCode] = useState('');
  const [newLabel, setNewLabel] = useState('');
  const [newNotes, setNewNotes] = useState('');
  const [creatingPatient, setCreatingPatient] = useState(false);

  const loadPatients = useCallback(async (token: string, query: string) => {
    setLoadingPatients(true);
    setDataError(null);
    try {
      const list = await listPatients(token, query || undefined);
      setPatients(list);
      setSelectedPatientId((prev) =>
        prev && list.some((p) => p.id === prev) ? prev : list[0]?.id ?? null
      );
    } catch (err) {
      const apiErr = err as ApiClientError;
      setDataError(apiErr.message ?? 'Unable to load coded patient profiles.');
    } finally {
      setLoadingPatients(false);
    }
  }, []);

  useEffect(() => {
    if (!authToken || !isApiConfigured()) {
      return;
    }
    const controller = new AbortController();
    listPatients(authToken, searchTerm || undefined, controller.signal)
      .then((list) => {
        setPatients(list);
        setSelectedPatientId((prev) =>
          prev && list.some((p) => p.id === prev) ? prev : list[0]?.id ?? null
        );
        setDataError(null);
      })
      .catch((err) => {
        if (err instanceof DOMException && err.name === 'AbortError') return;
        const apiErr = err as ApiClientError;
        setDataError(apiErr.message ?? 'Unable to load coded patient profiles.');
      });
    return () => controller.abort();
  }, [authToken, searchTerm]);

  useEffect(() => {
    if (!authToken || !selectedPatientId) {
      return;
    }
    const controller = new AbortController();
    fetchPatientHistory(authToken, selectedPatientId, controller.signal)
      .then((res) => setHistoryData(res))
      .catch((err) => {
        if (err instanceof DOMException && err.name === 'AbortError') return;
        const apiErr = err as ApiClientError;
        setDataError(apiErr.message ?? 'Unable to load longitudinal patient history.');
      });
    return () => controller.abort();
  }, [authToken, selectedPatientId]);

  const handleAuthSubmit = async (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    setAuthError(null);
    setAuthBusy(true);
    try {
      const res =
        authMode === 'login'
          ? await loginUser({ email, password })
          : await registerUser({ email, full_name: fullName, password, requested_role: role });
      setAuthSession(res.access_token, res.user);
      setPassword('');
    } catch (err) {
      const apiErr = err as ApiClientError;
      setAuthError(apiErr.message ?? 'Authentication failed.');
    } finally {
      setAuthBusy(false);
    }
  };

  const handleCreatePatient = async (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    if (!authToken) return;
    setCreatingPatient(true);
    setDataError(null);
    try {
      const created = await createPatient(authToken, {
        patient_code: newCode,
        display_label: newLabel,
        notes: newNotes || null,
      });
      setNewCode('');
      setNewLabel('');
      setNewNotes('');
      await loadPatients(authToken, searchTerm);
      setSelectedPatientId(created.id);
    } catch (err) {
      const apiErr = err as ApiClientError;
      setDataError(apiErr.message ?? 'Failed to create coded patient profile.');
    } finally {
      setCreatingPatient(false);
    }
  };

  const handleExportCsv = async () => {
    if (!authToken || !selectedPatientId) return;
    try {
      const csvText = await fetchPatientCsvText(authToken, selectedPatientId);
      const blob = new Blob([csvText], { type: 'text/csv;charset=utf-8;' });
      const url = URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.download = `${historyData?.patient.patient_code ?? 'patient'}_history.csv`;
      document.body.appendChild(link);
      link.click();
      link.remove();
      URL.revokeObjectURL(url);
    } catch (err) {
      setDataError(err instanceof Error ? err.message : 'CSV export failed.');
    }
  };

  return (
    <div className={styles.page}>
      <PageHeader
        eyebrow="Module 7 — Longitudinal Tracking"
        title="Patient History &amp; Tracking"
        subtitle="Authenticated management of pseudonymized patient profiles, historical LFT trajectories, and CSV exports."
        actions={
          authUser ? (
            <>
              <Link to="/assessment" className="btn btn-primary">
                Run &amp; Save New Assessment
              </Link>
              <button
                type="button"
                className="btn btn-secondary"
                onClick={() => {
                  clearAuthSession();
                  setPatients([]);
                  setHistoryData(null);
                }}
              >
                <LogOut size={16} aria-hidden="true" />
                Sign Out ({authUser.full_name})
              </button>
            </>
          ) : (
            <Link to="/assessment" className="btn btn-secondary">
              Continue Anonymous Assessment
            </Link>
          )
        }
      />

      <DisclaimerBanner compact />

      {!authUser ? (
        <section className="card" aria-labelledby="auth-card-heading">
          <h2 id="auth-card-heading" style={{ marginBottom: '0.5rem' }}>
            {authMode === 'login'
              ? 'Sign In to Access Coded Patient History'
              : 'Register Researcher / Clinician Account'}
          </h2>
          <p className={styles.mutedText} style={{ marginBottom: '1rem' }}>
            JWT session credentials stay in active browser memory only. Anonymous single-run
            assessments remain available without signing in.
          </p>

          <div className={styles.chipRow} style={{ marginBottom: '1rem' }}>
            <button
              type="button"
              className={`${styles.chipButton} ${authMode === 'login' ? styles.chipButtonActive : ''}`}
              onClick={() => {
                setAuthMode('login');
                setAuthError(null);
              }}
            >
              Sign In
            </button>
            <button
              type="button"
              className={`${styles.chipButton} ${authMode === 'register' ? styles.chipButtonActive : ''}`}
              onClick={() => {
                setAuthMode('register');
                setAuthError(null);
              }}
            >
              Create Account
            </button>
          </div>

          {authError ? (
            <StatusAlert variant="error" title="Authentication Error">
              <p>{authError}</p>
            </StatusAlert>
          ) : null}

          <form onSubmit={handleAuthSubmit} className={styles.section} style={{ marginTop: '0.75rem' }}>
            <div className={styles.filterBar}>
              <div className={styles.filterField}>
                <label htmlFor="auth-email" className={styles.filterLabel}>
                  Work / Research Email
                </label>
                <input
                  id="auth-email"
                  type="email"
                  required
                  className={styles.controlInput}
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  autoComplete="email"
                />
              </div>

              {authMode === 'register' ? (
                <>
                  <div className={styles.filterField}>
                    <label htmlFor="auth-fullname" className={styles.filterLabel}>
                      Full Name
                    </label>
                    <input
                      id="auth-fullname"
                      type="text"
                      required
                      minLength={2}
                      className={styles.controlInput}
                      value={fullName}
                      onChange={(e) => setFullName(e.target.value)}
                    />
                  </div>

                  <div className={styles.filterField}>
                    <label htmlFor="auth-role" className={styles.filterLabel}>
                      Account Scope
                    </label>
                    <select
                      id="auth-role"
                      className={styles.controlInput}
                      value={role}
                      onChange={(e) => setRole(e.target.value as 'researcher' | 'clinician')}
                    >
                      <option value="researcher">Researcher</option>
                      <option value="clinician">Clinician</option>
                    </select>
                  </div>
                </>
              ) : null}

              <div className={styles.filterField}>
                <label htmlFor="auth-password" className={styles.filterLabel}>
                  Password (min 8 chars)
                </label>
                <input
                  id="auth-password"
                  type="password"
                  required
                  minLength={8}
                  className={styles.controlInput}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  autoComplete={authMode === 'login' ? 'current-password' : 'new-password'}
                />
              </div>
            </div>

            <div>
              <button type="submit" className="btn btn-primary" disabled={authBusy}>
                <UserCheck size={17} aria-hidden="true" />
                {authBusy
                  ? 'Authenticating...'
                  : authMode === 'login'
                    ? 'Sign In'
                    : 'Register & Sign In'}
              </button>
            </div>
          </form>
        </section>
      ) : (
        <>
          {dataError ? (
            <StatusAlert variant="error" title="Patient History Error">
              <p>{dataError}</p>
            </StatusAlert>
          ) : null}

          <div className={styles.twoCol}>
            <section className="card" aria-labelledby="new-patient-heading">
              <h2
                id="new-patient-heading"
                style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginBottom: '0.75rem' }}
              >
                <PlusCircle size={19} color="var(--color-teal-primary)" aria-hidden="true" />
                Create Coded Patient Profile
              </h2>
              <form onSubmit={handleCreatePatient} className={styles.section}>
                <div className={styles.filterField}>
                  <label htmlFor="pat-code" className={styles.filterLabel}>
                    Coded Patient ID (letters, digits, dashes only — avoid hospital PII)
                  </label>
                  <input
                    id="pat-code"
                    type="text"
                    required
                    minLength={3}
                    className={styles.controlInput}
                    placeholder="e.g. PAT-2026-001"
                    value={newCode}
                    onChange={(e) => setNewCode(e.target.value)}
                  />
                </div>
                <div className={styles.filterField}>
                  <label htmlFor="pat-label" className={styles.filterLabel}>
                    Study Display Label
                  </label>
                  <input
                    id="pat-label"
                    type="text"
                    required
                    minLength={2}
                    className={styles.controlInput}
                    placeholder="e.g. Cohort Case #01"
                    value={newLabel}
                    onChange={(e) => setNewLabel(e.target.value)}
                  />
                </div>
                <div className={styles.filterField}>
                  <label htmlFor="pat-notes" className={styles.filterLabel}>
                    De-identified Study Note (optional)
                  </label>
                  <input
                    id="pat-notes"
                    type="text"
                    className={styles.controlInput}
                    value={newNotes}
                    onChange={(e) => setNewNotes(e.target.value)}
                  />
                </div>
                <div>
                  <button type="submit" className="btn btn-primary" disabled={creatingPatient}>
                    <PlusCircle size={17} aria-hidden="true" />
                    {creatingPatient ? 'Creating...' : 'Save Coded Profile'}
                  </button>
                </div>
              </form>
            </section>

            <section className="card" aria-labelledby="patient-directory-heading">
              <h2
                id="patient-directory-heading"
                style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginBottom: '0.75rem' }}
              >
                <Search size={19} color="var(--color-teal-primary)" aria-hidden="true" />
                Coded Patient Directory ({patients.length})
              </h2>
              <div className={styles.filterField} style={{ marginBottom: '0.75rem' }}>
                <label htmlFor="pat-search" className={styles.filterLabel}>
                  Search by Code or Label
                </label>
                <input
                  id="pat-search"
                  type="text"
                  className={styles.controlInput}
                  placeholder="Filter PAT-..."
                  value={searchTerm}
                  onChange={(e) => setSearchTerm(e.target.value)}
                />
              </div>

              {loadingPatients ? (
                <p className={styles.mutedText}>Loading profiles...</p>
              ) : patients.length === 0 ? (
                <p className={styles.mutedText}>
                  No coded patient profiles found for your account. Create one to start saving
                  longitudinal assessments.
                </p>
              ) : (
                <div className={styles.chipRow} role="list" aria-label="Coded patients">
                  {patients.map((p) => (
                    <button
                      key={p.id}
                      type="button"
                      onClick={() => setSelectedPatientId(p.id)}
                      className={`${styles.chipButton} ${
                        selectedPatientId === p.id ? styles.chipButtonActive : ''
                      }`}
                    >
                      {p.patient_code} ({p.assessment_count})
                    </button>
                  ))}
                </div>
              )}
            </section>
          </div>

          {historyData ? (
            <section className="card" aria-labelledby="selected-history-heading">
              <div
                style={{
                  display: 'flex',
                  flexWrap: 'wrap',
                  justifyContent: 'space-between',
                  alignItems: 'center',
                  gap: '0.75rem',
                  marginBottom: '1rem',
                }}
              >
                <div>
                  <h2 id="selected-history-heading" style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                    <History size={20} color="var(--color-teal-primary)" aria-hidden="true" />
                    {historyData.patient.patient_code} — {historyData.patient.display_label}
                  </h2>
                  <p className={styles.mutedText}>
                    {historyData.assessments.length} recorded LFT assessment(s)
                  </p>
                </div>

                <div style={{ display: 'flex', gap: '0.5rem', flexWrap: 'wrap' }}>
                  <button
                    type="button"
                    className="btn btn-secondary"
                    onClick={() => void handleExportCsv()}
                    disabled={historyData.assessments.length === 0}
                  >
                    <Download size={16} aria-hidden="true" />
                    Export CSV History
                  </button>
                </div>
              </div>

              {historyData.assessments.length === 0 ? (
                <StatusAlert variant="info" title="No Longitudinal Assessments Recorded Yet">
                  <p>
                    Go to <Link to="/assessment">Patient Assessment</Link> and select{' '}
                    <code>{historyData.patient.patient_code}</code> before submitting to record the
                    first assessment.
                  </p>
                </StatusAlert>
              ) : (
                <div
                  tabIndex={0}
                  role="region"
                  aria-labelledby="pat-hist-table-caption"
                  className="table-wrapper"
                >
                  <table className="data-table">
                    <caption id="pat-hist-table-caption">
                      Chronological LFT inputs and experimental ML predictions for{' '}
                      {historyData.patient.patient_code}
                    </caption>
                    <thead>
                      <tr>
                        <th scope="col">Date (UTC)</th>
                        <th scope="col">TB / DB (mg/dL)</th>
                        <th scope="col">ALP / SGPT / SGOT</th>
                        <th scope="col">ALB / A/G</th>
                        <th scope="col">Class</th>
                        <th scope="col">Est. Prob (Band)</th>
                        <th scope="col">Model</th>
                      </tr>
                    </thead>
                    <tbody>
                      {historyData.assessments.map((a) => {
                        const pred = a.predictions[a.predictions.length - 1];
                        return (
                          <tr key={a.id}>
                            <th scope="row">
                              {new Date(a.assessed_at).toISOString().slice(0, 16).replace('T', ' ')}
                            </th>
                            <td>
                              {a.total_bilirubin} / {a.direct_bilirubin}
                            </td>
                            <td>
                              {a.alkaline_phosphotase} / {a.sgpt} / {a.sgot}
                            </td>
                            <td>
                              {a.albumin} / {a.ag_ratio}
                            </td>
                            <td>
                              {pred ? `Selector ${pred.predicted_class}` : '—'}
                            </td>
                            <td>
                              {pred
                                ? `${(pred.class_1_probability * 100).toFixed(1)}% (${pred.experimental_band})`
                                : '—'}
                            </td>
                            <td>
                              <code>{pred?.model_key ?? '—'}</code>
                            </td>
                          </tr>
                        );
                      })}
                    </tbody>
                  </table>
                </div>
              )}
            </section>
          ) : null}
        </>
      )}
    </div>
  );
}
