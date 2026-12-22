import { useState } from 'react';
import { Link } from 'react-router-dom';
import {
  AlertCircle,
  BarChart3,
  CheckCircle2,
  ClipboardPlus,
  Download,
  Info,
  Trash2,
} from 'lucide-react';
import { DisclaimerBanner } from '../components/common/DisclaimerBanner';
import { PageHeader } from '../components/common/PageHeader';
import { StatusAlert } from '../components/common/StatusAlert';
import { ShapWaterfallChart } from '../components/explainability/ShapWaterfallChart';
import { ILPD_FEATURES } from '../constants/ilpd';
import { useAssessment } from '../context/useAssessment';
import { generateResearchPdfBlob } from '../services/reportsApi';
import styles from './ResultsPage.module.css';

export function ResultsPage() {
  const {
    latestAssessment,
    latestResearchAssessment,
    clearAllAssessmentData,
    authToken,
  } = useAssessment();
  const [downloadingPdf, setDownloadingPdf] = useState(false);
  const [pdfError, setPdfError] = useState<string | null>(null);

  const activePrediction =
    latestResearchAssessment?.v1Response.predicted_class ??
    latestAssessment?.response.prediction ??
    null;

  const activeResultLabel =
    latestResearchAssessment?.v1Response.class_label ??
    latestAssessment?.response.result ??
    '';

  const activeMessage =
    latestResearchAssessment?.v1Response.disclaimer ??
    latestAssessment?.response.message ??
    '';

  const activeTimestamp =
    latestResearchAssessment?.submittedAtIso ??
    latestAssessment?.submittedAtIso ??
    null;

  const activePayload =
    latestResearchAssessment?.payload ??
    latestAssessment?.payload ??
    null;

  const handleDownloadPdf = async () => {
    if (!activePayload) return;
    setDownloadingPdf(true);
    setPdfError(null);
    try {
      const { blob, filename } = await generateResearchPdfBlob({
        patient_inputs: activePayload,
        model_key: latestResearchAssessment?.modelKey ?? 'hybrid_ensemble',
        include_shap: true,
        shap_contributions: latestResearchAssessment?.shapResponse?.feature_contributions ?? null,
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
    } catch (err) {
      setPdfError(err instanceof Error ? err.message : 'Unable to generate PDF report.');
    } finally {
      setDownloadingPdf(false);
    }
  };

  return (
    <div className={styles.page}>
      <PageHeader
        eyebrow="Classification Output"
        title="Prediction Results"
        subtitle="Exact experimental ILPD classification, model-estimated probability (when returned by v1), SHAP feature drivers, and verified input echo."
        actions={
          <>
            <Link to="/assessment" className="btn btn-primary">
              <ClipboardPlus size={18} aria-hidden="true" />
              New Assessment
            </Link>
            {latestResearchAssessment?.shapResponse ? (
              <Link to="/explainability" className="btn btn-secondary">
                <BarChart3 size={17} aria-hidden="true" />
                Open Explainable AI
              </Link>
            ) : null}
            {activePrediction && activePayload ? (
              <button
                type="button"
                className="btn btn-secondary"
                onClick={() => void handleDownloadPdf()}
                disabled={downloadingPdf}
              >
                <Download size={17} aria-hidden="true" />
                {downloadingPdf ? 'Generating PDF...' : 'Download PDF Report'}
              </button>
            ) : null}
            {activePrediction ? (
              <button
                type="button"
                className="btn btn-subtle"
                onClick={clearAllAssessmentData}
              >
                <Trash2 size={17} aria-hidden="true" />
                Clear Result
              </button>
            ) : null}
          </>
        }
      />

      <DisclaimerBanner />

      {pdfError ? (
        <StatusAlert variant="error" title="PDF Generation Failed">
          <p>{pdfError}</p>
        </StatusAlert>
      ) : null}

      {activePrediction !== null && activePayload ? (
        <>
          <section aria-labelledby="result-card-heading" className={`card ${styles.resultCard}`}>
            <div className={styles.resultTop}>
              <span
                className={`${styles.classBadge} ${
                  activePrediction === 1
                    ? styles.selectorOneBadge
                    : styles.selectorTwoBadge
                }`}
              >
                {activePrediction === 1 ? (
                  <AlertCircle size={18} aria-hidden="true" />
                ) : (
                  <CheckCircle2 size={18} aria-hidden="true" />
                )}
                <span>Selector {activePrediction}</span>
              </span>
              {activeTimestamp ? (
                <span className={styles.timestamp}>
                  {new Intl.DateTimeFormat(undefined, {
                    dateStyle: 'medium',
                    timeStyle: 'short',
                  }).format(new Date(activeTimestamp))}{' '}
                  • Memory Only
                </span>
              ) : null}
            </div>

            <h2 id="result-card-heading">
              {activePrediction === 1
                ? 'Liver Disease Class (ILPD dataset)'
                : 'Non-Liver-Disease Class (ILPD dataset)'}
            </h2>

            <p className={styles.apiRawResult}>
              API Classification Label: <code>{activeResultLabel}</code>
            </p>

            {latestResearchAssessment ? (
              <div
                style={{
                  display: 'grid',
                  gap: '0.6rem',
                  padding: '0.9rem 1rem',
                  borderRadius: 'var(--radius-md)',
                  backgroundColor: 'var(--color-bg-teal-tint)',
                  border: '1px solid var(--color-teal-border)',
                }}
              >
                <p style={{ margin: 0, color: 'var(--color-navy-heading)' }}>
                  <strong>Model-Estimated Selector-1 Probability:</strong>{' '}
                  <code>
                    {(latestResearchAssessment.v1Response.class_1_probability * 100).toFixed(2)}%
                  </code>{' '}
                  (<code>{latestResearchAssessment.v1Response.class_1_probability.toFixed(4)}</code>)
                </p>
                <p style={{ margin: 0, fontSize: '0.875rem', color: 'var(--color-text-secondary)' }}>
                  Pipeline: <code>{latestResearchAssessment.v1Response.model_key}</code> • Version:{' '}
                  <code>{latestResearchAssessment.v1Response.model_version}</code> —{' '}
                  {latestResearchAssessment.v1Response.probability_note}
                </p>
                {latestResearchAssessment.v1Response.experimental_risk_band ? (
                  <p style={{ margin: 0, fontSize: '0.875rem', color: 'var(--color-navy-heading)' }}>
                    <strong>Experimental Partition:</strong>{' '}
                    <code>{latestResearchAssessment.v1Response.experimental_risk_band}</code>{' '}
                    <span style={{ color: 'var(--color-text-secondary)' }}>
                      ({latestResearchAssessment.v1Response.band_methodology_note})
                    </span>
                  </p>
                ) : null}
              </div>
            ) : null}

            <p className={styles.apiMessage}>{activeMessage}</p>

            {activePrediction === 2 ? (
              <StatusAlert variant="info" title="Important Interpretation Boundary">
                <p>
                  Selector 2 indicates the Non-Liver-Disease Class within the experimental ILPD
                  model. It is <strong>not</strong> proof of good health, does not predict mortality
                  absence, and does not rule out any medical condition.
                </p>
              </StatusAlert>
            ) : (
              <StatusAlert variant="info" title="ILPD Label Scope Reminder">
                <p>
                  The ILPD dataset labels presence or absence of liver patient group assignment
                  only. It does <strong>not</strong> measure clinical jaundice severity or patient
                  survival risk.
                </p>
              </StatusAlert>
            )}
          </section>

          {latestResearchAssessment?.shapResponse ? (
            <section aria-labelledby="results-shap-heading" className="card">
              <h2 id="results-shap-heading" style={{ marginBottom: '0.75rem' }}>
                Individual SHAP Explanation (Hybrid Soft-Voting Ensemble)
              </h2>
              <ShapWaterfallChart
                contributions={latestResearchAssessment.shapResponse.feature_contributions}
                baseValue={latestResearchAssessment.shapResponse.base_value}
                class1Probability={latestResearchAssessment.shapResponse.class_1_probability}
              />
            </section>
          ) : latestResearchAssessment?.shapErrorMessage ? (
            <StatusAlert variant="info" title="SHAP Explanation Unavailable">
              <p>{latestResearchAssessment.shapErrorMessage}</p>
            </StatusAlert>
          ) : null}

          <section aria-labelledby="submitted-inputs-heading">
            <h2 id="submitted-inputs-heading" className={styles.subHeading}>
              Submitted Input Values (Verified API Echo • Session Memory Only)
            </h2>
            <div
              tabIndex={0}
              role="region"
              aria-labelledby="submitted-table-caption"
              className="table-wrapper"
            >
              <table className="data-table">
                <caption id="submitted-table-caption">
                  Exact 10 ILPD parameters submitted to FastAPI and mapped cleanly without column
                  shifts
                </caption>
                <thead>
                  <tr>
                    <th scope="col">Feature</th>
                    <th scope="col">ILPD Column</th>
                    <th scope="col">Submitted Value</th>
                    <th scope="col">Unit</th>
                  </tr>
                </thead>
                <tbody>
                  {ILPD_FEATURES.map((spec) => (
                    <tr key={spec.formKey}>
                      <th scope="row">{spec.label}</th>
                      <td>
                        <code>{spec.datasetColumn}</code>
                      </td>
                      <td>
                        <strong>{String(activePayload[spec.formKey])}</strong>
                      </td>
                      <td>{spec.unit}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
        </>
      ) : (
        <section className={`card ${styles.emptyCard}`} aria-labelledby="no-result-heading">
          <div className={styles.emptyIcon} aria-hidden="true">
            <Info size={24} />
          </div>
          <h2 id="no-result-heading">No Assessment Result Yet</h2>
          <p className={styles.emptyCopy}>
            No prediction has been executed in the current browser session. Complete the 10-feature
            Patient Assessment form to request a FastAPI prediction and SHAP explanation.
          </p>
          <Link to="/assessment" className="btn btn-primary">
            <ClipboardPlus size={18} aria-hidden="true" />
            Open Patient Assessment Form
          </Link>
        </section>
      )}
    </div>
  );
}
