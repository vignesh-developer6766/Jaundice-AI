import { Database, Filter, GitFork } from 'lucide-react';
import { DisclaimerBanner } from '../components/common/DisclaimerBanner';
import { PageHeader } from '../components/common/PageHeader';
import { StatCard } from '../components/common/StatCard';
import { ILPD_DATASET_FACTS, ILPD_FEATURES } from '../constants/ilpd';
import styles from './InfoPage.module.css';

export function DatasetPage() {
  return (
    <div className={styles.page}>
      <PageHeader
        eyebrow="Dataset Documentation"
        title="Dataset & Project Information"
        subtitle="Verified structure, cleaning steps, and class distribution of the Indian Liver Patient Dataset (ILPD)."
      />

      <DisclaimerBanner compact />

      <div className={styles.gridThree}>
        <StatCard
          label="Original UCI Dataset"
          value={`${ILPD_DATASET_FACTS.rawRows} × ${ILPD_DATASET_FACTS.rawColumns}`}
          detail="583 records and 11 columns (10 features + Selector)"
          icon={<Database size={18} />}
        />
        <StatCard
          label="After Duplicate Removal"
          value={`${ILPD_DATASET_FACTS.deduplicatedRows} rows`}
          detail={`${ILPD_DATASET_FACTS.duplicateRowsRemoved} exact duplicate records dropped`}
          icon={<Filter size={18} />}
        />
        <StatCard
          label="Stratified Split (80/20)"
          value={`${ILPD_DATASET_FACTS.trainRows} / ${ILPD_DATASET_FACTS.testRows}`}
          detail={`random_state=${ILPD_DATASET_FACTS.randomState} in exploration notebook`}
          icon={<GitFork size={18} />}
        />
      </div>

      <article className={`card ${styles.cardBlock}`}>
        <h2>Target Variable &amp; Class Imbalance</h2>
        <p className={styles.bodyText}>
          Source: <strong>{ILPD_DATASET_FACTS.sourceName}</strong>.
        </p>
        <ul className={styles.list}>
          <li>
            <strong>Selector 1 (Liver-disease class):</strong>{' '}
            {ILPD_DATASET_FACTS.selector1BeforeDedup} records raw →{' '}
            <strong>{ILPD_DATASET_FACTS.selector1AfterDedup}</strong> records after duplicate
            removal (~71.2%).
          </li>
          <li>
            <strong>Selector 2 (Non-liver-disease class):</strong>{' '}
            {ILPD_DATASET_FACTS.selector2BeforeDedup} records raw →{' '}
            <strong>{ILPD_DATASET_FACTS.selector2AfterDedup}</strong> records after duplicate
            removal (~28.8%).
          </li>
          <li>
            <strong>Missing values:</strong> {ILPD_DATASET_FACTS.missingValuesCount} missing entries
            in <code>{ILPD_DATASET_FACTS.missingValuesColumn}</code> only; handled via median
            imputation inside the ML preprocessing pipeline.
          </li>
        </ul>
      </article>

      <section aria-labelledby="feature-dict-heading" className={styles.section}>
        <h2 id="feature-dict-heading">10 ILPD Input Features</h2>
        <div
          tabIndex={0}
          role="region"
          aria-labelledby="feature-dict-caption"
          className="table-wrapper"
        >
          <table className="data-table">
            <caption id="feature-dict-caption">
              Complete feature dictionary (without fabricated clinical reference intervals)
            </caption>
            <thead>
              <tr>
                <th scope="col">Column</th>
                <th scope="col">Full Name</th>
                <th scope="col">Unit</th>
                <th scope="col">Input Constraint</th>
              </tr>
            </thead>
            <tbody>
              {ILPD_FEATURES.map((f) => (
                <tr key={f.formKey}>
                  <th scope="row">
                    <code>{f.datasetColumn}</code>
                  </th>
                  <td>{f.label}</td>
                  <td>{f.unit}</td>
                  <td>{f.helperText}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      <article className={`card ${styles.cardBlock}`}>
        <h2>Module C Public-Health Datasets (WHO GHO)</h2>
        <p className={styles.bodyText}>
          Global mortality dashboards are powered strictly by open World Health Organization Global
          Health Observatory (<strong>WHO Open Data / CC BY 4.0 IGO</strong>) tables stored in{' '}
          <code>data/public_health/processed/</code> and completely separated from ILPD patient
          classification:
        </p>
        <ul className={styles.list}>
          <li>
            <strong>SA_0000001457 (2019 Cirrhosis):</strong> Age-standardized liver cirrhosis death
            rates per 100,000 across 180 countries, 3 sexes, and 2 age groups (<code>15+ years</code>
            , <code>All ages</code>).
          </li>
          <li>
            <strong>SA_0000001457_ARCHIVED (2000–2005, 2012):</strong> Archived 15+ cirrhosis trend
            series across 107 countries (35 missing numeric entries dropped transparently).
          </li>
          <li>
            <strong>HEPATITIS_DEATHS_RATE (2015–2024):</strong> Chronic hepatitis B and C death
            rates per 100,000 across Global, WHO Regions, and reporting countries.
          </li>
          <li>
            <strong>HEPATITIS_HBV_DEATHS_NUM (2022):</strong> Absolute chronic HBV deaths across
            159 reporting countries.
          </li>
        </ul>
      </article>
    </div>
  );
}
