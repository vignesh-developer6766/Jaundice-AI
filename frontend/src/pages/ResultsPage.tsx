import { Link } from 'react-router-dom';
import {
  AlertCircle,
  CheckCircle2,
  ClipboardPlus,
  Info,
  Trash2,
} from 'lucide-react';
import { DisclaimerBanner } from '../components/common/DisclaimerBanner';
import { PageHeader } from '../components/common/PageHeader';
import { StatusAlert } from '../components/common/StatusAlert';
import { ILPD_FEATURES } from '../constants/ilpd';
import { useAssessment } from '../context/useAssessment';
import styles from './ResultsPage.module.css';

export function ResultsPage() {
  const { latestAssessment, clearAllAssessmentData } = useAssessment();

  return (
    <div className={styles.page}>
      <PageHeader
        eyebrow="Classification Output"
        title="Prediction Results"
        subtitle="Displays the exact experimental ILPD class returned by FastAPI without probabilities or fabricated explanations."
        actions={
          <>
            <Link to="/assessment" className="btn btn-primary">
              <ClipboardPlus size={18} aria-hidden="true" />
              New Assessment
            </Link>
            {latestAssessment ? (
              <button
                type="button"
                className="btn btn-secondary"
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

      {latestAssessment ? (
        <>
          <section aria-labelledby="result-card-heading" className={`card ${styles.resultCard}`}>
            <div className={styles.resultTop}>
              <span
                className={`${styles.classBadge} ${
                  latestAssessment.response.prediction === 1
                    ? styles.selectorOneBadge
                    : styles.selectorTwoBadge
                }`}
              >
                {latestAssessment.response.prediction === 1 ? (
                  <AlertCircle size={18} aria-hidden="true" />
                ) : (
                  <CheckCircle2 size={18} aria-hidden="true" />
                )}
                <span>Selector {latestAssessment.response.prediction}</span>
              </span>
              <span className={styles.timestamp}>
                {new Intl.DateTimeFormat(undefined, {
                  dateStyle: 'medium',
                  timeStyle: 'short',
                }).format(new Date(latestAssessment.submittedAtIso))}{' '}
                • Session Output Only
              </span>
            </div>

            <h2 id="result-card-heading">
              {latestAssessment.response.prediction === 1
                ? 'Liver Disease Class (ILPD dataset)'
                : 'Non-Liver-Disease Class (ILPD dataset)'}
            </h2>

            <p className={styles.apiRawResult}>
              API Classification String: <code>{latestAssessment.response.result}</code>
            </p>
            <p className={styles.apiMessage}>{latestAssessment.response.message}</p>

            {latestAssessment.response.prediction === 2 ? (
              <StatusAlert variant="info" title="Important Interpretation Boundary">
                <p>
                  Selector 2 indicates the Non-Liver-Disease Class within the experimental ILPD
                  model. It is <strong>not</strong> proof of good health and does not rule out any
                  medical condition.
                </p>
              </StatusAlert>
            ) : null}
          </section>

          <section aria-labelledby="submitted-inputs-heading">
            <h2 id="submitted-inputs-heading" className={styles.subHeading}>
              Submitted Input Values (Session Memory Only)
            </h2>
            <div
              tabIndex={0}
              role="region"
              aria-labelledby="submitted-caption"
              className="table-wrapper"
            >
              <table className="data-table">
                <caption id="submitted-caption">
                  10 laboratory parameters sent for this classification
                </caption>
                <thead>
                  <tr>
                    <th scope="col">Parameter</th>
                    <th scope="col">ILPD Column</th>
                    <th scope="col">Submitted Value</th>
                    <th scope="col">Unit</th>
                  </tr>
                </thead>
                <tbody>
                  {ILPD_FEATURES.map((feature) => (
                    <tr key={feature.formKey}>
                      <th scope="row">{feature.label}</th>
                      <td>
                        <code>{feature.datasetColumn}</code>
                      </td>
                      <td>{String(latestAssessment.payload[feature.formKey])}</td>
                      <td>{feature.unit}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
        </>
      ) : (
        <section className={styles.emptySection} aria-labelledby="empty-results-heading">
          <StatusAlert
            variant="info"
            title="No Prediction Result in Active Session"
          >
            <p>
              Submit the 10 ILPD features from the Patient Assessment page once the FastAPI backend
              is connected in Phase 2 to view a live Selector 1 or Selector 2 output here.
            </p>
          </StatusAlert>

          <article className={`card ${styles.guideCard}`}>
            <div className={styles.guideHeader}>
              <Info size={20} className={styles.guideIcon} aria-hidden="true" />
              <h2 id="empty-results-heading">How Prediction Outputs Are Displayed</h2>
            </div>
            <div className={styles.classGrid}>
              <div className={styles.classBox}>
                <h3>Selector 1 — Liver Disease Class (ILPD dataset)</h3>
                <p>
                  Returned when the Random Forest pipeline classifies the input vector into ILPD
                  Selector class 1. Requires medical review by a qualified clinician.
                </p>
              </div>
              <div className={styles.classBox}>
                <h3>Selector 2 — Non-Liver-Disease Class (ILPD dataset)</h3>
                <p>
                  Returned when the pipeline classifies the input vector into ILPD Selector class 2.
                  This does <strong>not</strong> constitute proof of good health.
                </p>
              </div>
            </div>
            <p className={styles.scopeNote}>
              Prediction-only interface: model probability percentages, confidence scores, and
              fabricated SHAP feature attributions are intentionally excluded.
            </p>
            <div>
              <Link to="/assessment" className="btn btn-primary">
                <ClipboardPlus size={18} aria-hidden="true" />
                Go to Patient Assessment
              </Link>
            </div>
          </article>
        </section>
      )}
    </div>
  );
}
