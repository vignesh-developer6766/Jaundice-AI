import { useState } from 'react';
import { Download, FileText, ShieldCheck } from 'lucide-react';
import { Link } from 'react-router-dom';
import { DisclaimerBanner } from '../components/common/DisclaimerBanner';
import { PageHeader } from '../components/common/PageHeader';
import { StatusAlert } from '../components/common/StatusAlert';
import { useAssessment } from '../context/useAssessment';
import { generateResearchPdfBlob } from '../services/reportsApi';
import styles from './ResearchPages.module.css';

export function MedicalReportsPage() {
  const { latestResearchAssessment, latestAssessment, authToken } = useAssessment();
  const [patientCode, setPatientCode] = useState('');
  const [notes, setNotes] = useState('');
  const [includeShap, setIncludeShap] = useState(true);
  const [downloading, setDownloading] = useState(false);
  const [statusMessage, setStatusMessage] = useState<{
    variant: 'error' | 'success';
    text: string;
  } | null>(null);

  const activePayload =
    latestResearchAssessment?.payload ?? latestAssessment?.payload ?? null;

  const handleGenerateReport = async () => {
    if (!activePayload) return;
    setDownloading(true);
    setStatusMessage(null);
    try {
      const { blob, filename, reportId } = await generateResearchPdfBlob({
        patient_inputs: activePayload,
        model_key: latestResearchAssessment?.modelKey ?? 'hybrid_ensemble',
        include_shap: includeShap,
        shap_contributions:
          includeShap && latestResearchAssessment?.shapResponse
            ? latestResearchAssessment.shapResponse.feature_contributions
            : null,
        patient_code: patientCode,
        notes,
        token: authToken,
      });

      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = filename;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);

      setStatusMessage({
        variant: 'success',
        text: `Downloaded ${filename}${reportId ? ` (Report ID: ${reportId})` : ''}.`,
      });
    } catch (err) {
      setStatusMessage({
        variant: 'error',
        text: err instanceof Error ? err.message : 'PDF generation failed.',
      });
    } finally {
      setDownloading(false);
    }
  };

  return (
    <div className={styles.page}>
      <PageHeader
        eyebrow="Module 8 — Research Report Exports"
        title="Medical Assessment Reports (PDF)"
        subtitle="Generate structured non-diagnostic PDF summaries with Report ID, all 10 LFT inputs, model probability note, embedded SHAP chart, and research disclaimers."
        actions={
          <Link to="/results" className="btn btn-secondary">
            View Active Prediction
          </Link>
        }
      />

      <DisclaimerBanner compact />

      {statusMessage ? (
        <StatusAlert
          variant={statusMessage.variant === 'error' ? 'error' : 'success'}
          title={statusMessage.variant === 'error' ? 'PDF Export Failed' : 'PDF Report Generated'}
        >
          <p>{statusMessage.text}</p>
        </StatusAlert>
      ) : null}

      <section className="card" aria-labelledby="report-preview-heading">
        <h2
          id="report-preview-heading"
          style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginBottom: '0.75rem' }}
        >
          <FileText size={20} color="var(--color-teal-primary)" aria-hidden="true" />
          Generate Experimental PDF Report
        </h2>

        {activePayload ? (
          <div className={styles.section}>
            <p className={styles.mutedText}>
              Active session ready:{' '}
              <strong>
                {latestResearchAssessment?.v1Response.class_label ??
                  latestAssessment?.response.result}
              </strong>{' '}
              ({latestResearchAssessment?.v1Response.model_key ?? 'hybrid_ensemble'}).
            </p>

            <div className={styles.filterBar}>
              <div className={styles.filterField}>
                <label htmlFor="pdf-patient-code" className={styles.filterLabel}>
                  Coded Reference (optional, no hospital PII)
                </label>
                <input
                  id="pdf-patient-code"
                  type="text"
                  className={styles.controlInput}
                  placeholder="e.g. STUDY-001"
                  value={patientCode}
                  onChange={(e) => setPatientCode(e.target.value)}
                />
              </div>

              <div className={styles.filterField}>
                <label htmlFor="pdf-include-shap" className={styles.filterLabel}>
                  Explainability Section
                </label>
                <select
                  id="pdf-include-shap"
                  className={styles.controlInput}
                  value={includeShap ? 'yes' : 'no'}
                  onChange={(e) => setIncludeShap(e.target.value === 'yes')}
                >
                  <option value="yes">Include SHAP Chart &amp; Feature Table</option>
                  <option value="no">Omit SHAP Section</option>
                </select>
              </div>
            </div>

            <div className={styles.filterField}>
              <label htmlFor="pdf-notes" className={styles.filterLabel}>
                Research Notes (optional, safely escaped &amp; wrapped)
              </label>
              <textarea
                id="pdf-notes"
                rows={3}
                className={styles.controlInput}
                placeholder="Optional cohort context or testing notes..."
                value={notes}
                onChange={(e) => setNotes(e.target.value)}
              />
            </div>

            <div>
              <button
                type="button"
                className="btn btn-primary"
                onClick={() => void handleGenerateReport()}
                disabled={downloading}
              >
                <Download size={17} aria-hidden="true" />
                {downloading ? 'Building PDF...' : 'Generate & Download PDF'}
              </button>
            </div>

            <p className={styles.mutedText} style={{ display: 'flex', alignItems: 'center', gap: '0.4rem' }}>
              <ShieldCheck size={16} color="var(--color-teal-primary)" aria-hidden="true" />
              Generated PDFs omit fake hospital branding or physician signatures and carry an explicit
              non-diagnostic notice.
            </p>
          </div>
        ) : (
          <StatusAlert variant="info" title="No Active Assessment Yet">
            <p>
              Complete a run on <Link to="/assessment">Patient Assessment</Link> first, then return
              here (or click <em>Download PDF Report</em> on Prediction Results) to export your PDF.
            </p>
          </StatusAlert>
        )}
      </section>
    </div>
  );
}
