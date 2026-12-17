import { Link } from 'react-router-dom';
import {
  ArrowRight,
  ClipboardPlus,
  Cpu,
  Database,
  FileCheck2,
  FlaskConical,
  LayoutDashboard,
  ShieldCheck,
} from 'lucide-react';
import { DisclaimerBanner } from '../components/common/DisclaimerBanner';
import styles from './HomePage.module.css';

export function HomePage() {
  return (
    <div className={styles.page}>
      <section className={`card ${styles.hero}`} aria-labelledby="page-title">
        <div className={styles.heroContent}>
          <span className={styles.badge}>
            <FlaskConical size={16} aria-hidden="true" />
            Experimental ML Research Application
          </span>
          <h1 id="page-title" tabIndex={-1}>
            Jaundice AI — ILPD Liver Disease Classification Interface
          </h1>
          <p className={styles.lead}>
            An educational and research web interface built around the Indian Liver Patient Dataset
            (ILPD) and a scikit-learn Random Forest classification pipeline. Enter 10 standard
            laboratory parameters to evaluate experimental Selector 1 / Selector 2 outputs once the
            FastAPI inference service is connected.
          </p>
          <div className={styles.ctaRow}>
            <Link to="/assessment" className="btn btn-primary">
              <ClipboardPlus size={18} aria-hidden="true" />
              Start Patient Assessment
              <ArrowRight size={16} aria-hidden="true" />
            </Link>
            <Link to="/dashboard" className="btn btn-secondary">
              <LayoutDashboard size={18} aria-hidden="true" />
              Open Research Dashboard
            </Link>
          </div>
        </div>
      </section>

      <DisclaimerBanner />

      <section aria-labelledby="workflow-heading" className={styles.section}>
        <h2 id="workflow-heading">Application Workflow</h2>
        <div className={styles.gridThree}>
          <article className={`card ${styles.stepCard}`}>
            <span className={styles.stepNumber}>Step 1</span>
            <h3>Structured Lab Input</h3>
            <p>
              Enter the 10 verified ILPD features (Age, Gender, TB, DB, Alkphos, Sgpt, Sgot, TP,
              ALB, and A/G Ratio) with client-side numeric and range validation.
            </p>
          </article>

          <article className={`card ${styles.stepCard}`}>
            <span className={styles.stepNumber}>Step 2</span>
            <h3>Pipeline Preprocessing</h3>
            <p>
              The backend scikit-learn pipeline applies median numeric imputation, standard scaling,
              and Gender one-hot encoding before running the trained Random Forest classifier.
            </p>
          </article>

          <article className={`card ${styles.stepCard}`}>
            <span className={styles.stepNumber}>Step 3</span>
            <h3>Classification Output</h3>
            <p>
              Displays the exact ILPD class returned by FastAPI—Selector 1 (Liver Disease Class) or
              Selector 2 (Non-Liver-Disease Class)—alongside the mandatory medical disclaimer.
            </p>
          </article>
        </div>
      </section>

      <section aria-labelledby="explore-heading" className={styles.section}>
        <h2 id="explore-heading">Explore Project Documentation</h2>
        <div className={styles.gridTwo}>
          <Link to="/model" className={`card ${styles.navCard}`}>
            <span className={styles.navCardIcon} aria-hidden="true">
              <Cpu size={20} />
            </span>
            <div>
              <h3>About the ML Model</h3>
              <p>Review preprocessing steps, pipeline architecture, and observed notebook metrics.</p>
            </div>
          </Link>

          <Link to="/dataset" className={`card ${styles.navCard}`}>
            <span className={styles.navCardIcon} aria-hidden="true">
              <Database size={20} />
            </span>
            <div>
              <h3>Dataset &amp; Project Info</h3>
              <p>Inspect UCI ILPD record counts, duplicate removal, and all 10 feature definitions.</p>
            </div>
          </Link>

          <Link to="/results" className={`card ${styles.navCard}`}>
            <span className={styles.navCardIcon} aria-hidden="true">
              <FileCheck2 size={20} />
            </span>
            <div>
              <h3>Prediction Results</h3>
              <p>Inspect your active session classification output and submitted feature summary.</p>
            </div>
          </Link>

          <Link to="/disclaimer" className={`card ${styles.navCard}`}>
            <span className={styles.navCardIcon} aria-hidden="true">
              <ShieldCheck size={20} />
            </span>
            <div>
              <h3>Disclaimer &amp; Privacy</h3>
              <p>Read scientific limitations, zero-storage guarantees, and data handling rules.</p>
            </div>
          </Link>
        </div>
      </section>
    </div>
  );
}
