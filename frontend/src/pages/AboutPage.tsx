import { BookOpen, FlaskConical, ShieldAlert } from 'lucide-react';
import { DisclaimerBanner } from '../components/common/DisclaimerBanner';
import { PageHeader } from '../components/common/PageHeader';
import { StatusAlert } from '../components/common/StatusAlert';
import styles from './InfoPage.module.css';

export function AboutPage() {
  return (
    <div className={styles.page}>
      <PageHeader
        eyebrow="Research Context"
        title="About Jaundice AI"
        subtitle="Academic context, scope boundaries, and future clinical data requirements for the research study."
      />

      <DisclaimerBanner />

      <div className={styles.gridTwo}>
        <article className={`card ${styles.cardBlock}`}>
          <div className={styles.cardTitleRow}>
            <BookOpen size={20} className={styles.icon} aria-hidden="true" />
            <h2>Research Alignment</h2>
          </div>
          <p className={styles.bodyText}>
            Jaundice AI implements an educational full-stack ML &amp; public-health research
            platform inspired by{' '}
            <em>
              &ldquo;An AI-Driven Framework for Jaundice Severity and Patient Mortality Risk
              Estimation&rdquo;
            </em>
            . It combines:
          </p>
          <ul className={styles.list}>
            <li>
              <strong>Module A (ML Classification):</strong> Logistic Regression, Random Forest,
              XGBoost, stacking, and a CV ROC-AUC weighted Soft-Voting Ensemble trained with              leakage-free fold-wise SMOTE.
            </li>
            <li>
              <strong>Module B (Explainable AI):</strong> ExactExplainer Shapley values in
              Selector-1 probability space.
            </li>
            <li>
              <strong>Module C (Public-Health Surveillance):</strong> WHO Global Health
              Observatory cirrhosis and viral hepatitis mortality datasets.
            </li>
          </ul>
        </article>

        <article className={`card ${styles.cardBlock}`}>
          <div className={styles.cardTitleRow}>
            <ShieldAlert size={20} className={styles.icon} aria-hidden="true" />
            <h2>What ILPD Supports vs. Does Not Support</h2>
          </div>
          <ul className={styles.list}>
            <li>
              <strong>Supported:</strong> Experimental binary ILPD classification (Selector 1 vs
              Selector 2) and model-estimated Selector-1 class probabilities.
            </li>
            <li>
              <strong>Not Supported by ILPD:</strong> Clinical jaundice severity grading (Mild /
              Moderate / Severe), individual survival prediction, or MELD / Child-Pugh clinical
              staging—because ILPD contains no severity or patient survival outcome labels.
            </li>
          </ul>
        </article>
      </div>

      <StatusAlert variant="info" title="Future Work for Severity &amp; Mortality Modeling">
        <p>
          <FlaskConical
            size={16}
            style={{ verticalAlign: 'text-bottom', marginRight: '0.35rem' }}
            aria-hidden="true"
          />
          Supporting true clinical jaundice severity or individual mortality estimation requires
          prospective, ethics-approved longitudinal cohorts capturing graded bilirubin/clinical
          severity scores, etiology, INR/creatinine (MELD inputs), and time-to-event outcomes—which
          future phases of research may collect separately.
        </p>
      </StatusAlert>
    </div>
  );
}
