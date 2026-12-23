import { Link } from 'react-router-dom';
import {
  ArrowRight,
  BarChart3,
  ClipboardPlus,
  Cpu,
  Database,
  FileCheck2,
  FlaskConical,
  Globe2,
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
            Clinical Intelligence &amp; Research Platform
          </span>
          <h1 id="page-title" tabIndex={-1}>
            Jaundice AI — ILPD Risk, Explainable AI &amp; Global Mortality Analytics
          </h1>
          <p className={styles.lead}>
            An educational healthcare AI research platform built around the study{' '}
            <em>
              &ldquo;An AI-Driven Framework for Jaundice Severity and Patient Mortality Risk
              Estimation&rdquo;
            </em>
            . Combines a hybrid soft-voting ML ensemble on the Indian Liver Patient Dataset (ILPD),
            ExactExplainer SHAP attributions, and WHO Global Health Observatory liver mortality
            analytics.
          </p>
          <div className={styles.ctaRow}>
            <Link to="/assessment" className="btn btn-primary">
              <ClipboardPlus size={18} aria-hidden="true" />
              Start Patient Assessment
              <ArrowRight size={16} aria-hidden="true" />
            </Link>
            <Link to="/analytics" className="btn btn-secondary">
              <Globe2 size={18} aria-hidden="true" />
              Explore Global Analytics
            </Link>
            <Link to="/dashboard" className="btn btn-subtle">
              <LayoutDashboard size={18} aria-hidden="true" />
              Open Dashboard
            </Link>
          </div>
        </div>
      </section>

      <DisclaimerBanner />

      <section aria-labelledby="modules-heading" className={styles.section}>
        <h2 id="modules-heading">Three Core Platform Modules</h2>
        <div className={styles.gridThree}>
          <article className={`card ${styles.stepCard}`}>
            <span className={styles.stepNumber}>Module A</span>
            <h3>Patient Risk Assessment</h3>
            <p>
              Enter 10 validated ILPD laboratory inputs and evaluate Logistic Regression, Random
              Forest, XGBoost, stacking, or the CV ROC-AUC weighted Hybrid Soft-Voting Ensemble
              (experimental Selector 1 / Selector 2 output).
            </p>
          </article>

          <article className={`card ${styles.stepCard}`}>
            <span className={styles.stepNumber}>Module B</span>
            <h3>Explainable AI (SHAP)</h3>
            <p>
              Inspect ExactExplainer Shapley values in Selector-1 probability space showing how each
              laboratory parameter shifted an individual prediction relative to the training
              background baseline.
            </p>
          </article>

          <article className={`card ${styles.stepCard}`}>
            <span className={styles.stepNumber}>Module C</span>
            <h3>WHO Global Mortality Analytics</h3>
            <p>
              Explore real WHO Global Health Observatory cirrhosis and chronic viral hepatitis
              mortality rates across 180 countries, years (2000–2024), sex, and available age
              brackets—strictly separate from patient inference.
            </p>
          </article>
        </div>
      </section>

      <section aria-labelledby="explore-heading" className={styles.section}>
        <h2 id="explore-heading">Navigate Platform Sections</h2>
        <div className={styles.gridTwo}>
          <Link to="/explainability" className={`card ${styles.navCard}`}>
            <span className={styles.navCardIcon} aria-hidden="true">
              <BarChart3 size={20} />
            </span>
            <div>
              <h3>Explainable AI (SHAP)</h3>
              <p>Review global feature rankings across 114 test cases and individual waterfalls.</p>
            </div>
          </Link>

          <Link to="/model" className={`card ${styles.navCard}`}>
            <span className={styles.navCardIcon} aria-hidden="true">
              <Cpu size={20} />
            </span>
            <div>
              <h3>Model Performance &amp; Audit</h3>
              <p>Inspect CV and test benchmarks alongside our paper confusion-matrix verification.</p>
            </div>
          </Link>

          <Link to="/dataset" className={`card ${styles.navCard}`}>
            <span className={styles.navCardIcon} aria-hidden="true">
              <Database size={20} />
            </span>
            <div>
              <h3>Dataset Provenance</h3>
              <p>Inspect UCI ILPD preprocessing (583 → 570 rows) and WHO GHO data terms.</p>
            </div>
          </Link>

          <Link to="/results" className={`card ${styles.navCard}`}>
            <span className={styles.navCardIcon} aria-hidden="true">
              <FileCheck2 size={20} />
            </span>
            <div>
              <h3>Prediction Results</h3>
              <p>View current session Selector classification, probability note, and SHAP drivers.</p>
            </div>
          </Link>

          <Link to="/disclaimer" className={`card ${styles.navCard}`}>
            <span className={styles.navCardIcon} aria-hidden="true">
              <ShieldCheck size={20} />
            </span>
            <div>
              <h3>Disclaimer &amp; Privacy</h3>
              <p>Scientific boundaries, ILPD vs severity limits, and zero-storage policy.</p>
            </div>
          </Link>
        </div>
      </section>
    </div>
  );
}
