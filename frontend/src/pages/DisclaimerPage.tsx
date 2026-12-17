import { Lock, ShieldAlert, ShieldCheck } from 'lucide-react';
import { DisclaimerBanner } from '../components/common/DisclaimerBanner';
import { PageHeader } from '../components/common/PageHeader';
import styles from './InfoPage.module.css';

export function DisclaimerPage() {
  return (
    <div className={styles.page}>
      <PageHeader
        eyebrow="Safety & Governance"
        title="Scientific Disclaimer & Privacy Policy"
        subtitle="Clear boundaries on educational use, clinical limitations, and zero-persistence data handling."
      />

      <DisclaimerBanner />

      <div className={styles.gridTwo}>
        <article className={`card ${styles.cardBlock}`}>
          <div className={styles.cardTitleRow}>
            <ShieldAlert size={20} className={styles.icon} aria-hidden="true" />
            <h2>Scientific &amp; Clinical Limitations</h2>
          </div>
          <ul className={styles.list}>
            <li>
              <strong>Not a diagnostic system:</strong> Jaundice AI is an experimental machine
              learning demo trained on a small historical dataset (570 deduplicated ILPD rows).
            </li>
            <li>
              <strong>No severity estimation:</strong> It does not diagnose jaundice etiology, grade
              jaundice severity, or recommend treatments or clinical reference ranges.
            </li>
            <li>
              <strong>Dataset constraints:</strong> The ILPD cohort is imbalanced (406 Selector 1 vs
              164 Selector 2) and lacks broader population validation, so predictions may not
              generalize to clinical settings.
            </li>
            <li>
              <strong>Selector 2 meaning:</strong> Receiving Selector 2 (Non-Liver-Disease Class)
              reflects only a model class assignment and is <strong>never</strong> proof of good
              health.
            </li>
          </ul>
        </article>

        <article className={`card ${styles.cardBlock}`}>
          <div className={styles.cardTitleRow}>
            <Lock size={20} className={styles.icon} aria-hidden="true" />
            <h2>Privacy &amp; Data Handling</h2>
          </div>
          <ul className={styles.list}>
            <li>
              <strong>No database persistence:</strong> Entered laboratory measurements are not
              saved to any database.
            </li>
            <li>
              <strong>No browser storage:</strong> This application does not write patient inputs or
              results to <code>localStorage</code>, <code>sessionStorage</code>, IndexedDB, or
              cookies.
            </li>
            <li>
              <strong>No tracking analytics:</strong> Third-party analytics and telemetry scripts
              are not used.
            </li>
            <li>
              <strong>Ephemeral session memory:</strong> Values exist solely in React component
              state and are cleared immediately when you click Clear/Reset or refresh the page.
            </li>
          </ul>
        </article>
      </div>

      <article className={`card ${styles.cardBlock}`}>
        <div className={styles.cardTitleRow}>
          <ShieldCheck size={20} className={styles.icon} aria-hidden="true" />
          <h2>Security &amp; Synthetic Testing Guidance</h2>
        </div>
        <p className={styles.bodyText}>
          Please avoid entering real personally identifiable patient information when testing this
          experimental interface. Use synthetic laboratory numbers (such as the form&apos;s{' '}
          <strong>Load Synthetic Sample</strong> control) during software and API verification. In
          production deployment, all API communication uses HTTPS with strict origin-restricted CORS.
        </p>
      </article>
    </div>
  );
}
