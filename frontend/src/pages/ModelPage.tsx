import { Cpu, GitBranch, Layers, ShieldAlert } from 'lucide-react';
import { DisclaimerBanner } from '../components/common/DisclaimerBanner';
import { PageHeader } from '../components/common/PageHeader';
import { StatusAlert } from '../components/common/StatusAlert';
import styles from './InfoPage.module.css';

export function ModelPage() {
  return (
    <div className={styles.page}>
      <PageHeader
        eyebrow="Model Architecture"
        title="About the Machine Learning Model"
        subtitle="Technical summary of the scikit-learn classification pipeline and verified exploration notebook metrics."
      />

      <DisclaimerBanner compact />

      <div className={styles.gridTwo}>
        <article className={`card ${styles.cardBlock}`}>
          <div className={styles.cardTitleRow}>
            <Layers size={20} className={styles.icon} aria-hidden="true" />
            <h2>Preprocessing Pipeline</h2>
          </div>
          <p className={styles.bodyText}>
            The deployed model artifact (<code>models/liver_disease_pipeline.pkl</code>) is a
            unified scikit-learn <code>Pipeline</code> built with <code>ColumnTransformer</code>{' '}
            (serialized with scikit-learn <code>1.6.1</code>):
          </p>
          <ul className={styles.list}>
            <li>
              <strong>Numeric branch (9 features):</strong> <code>SimpleImputer(strategy=&quot;median&quot;)</code>{' '}
              followed by <code>StandardScaler()</code> for <code>Age</code>, <code>TB</code>,{' '}
              <code>DB</code>, <code>Alkphos</code>, <code>Sgpt</code>, <code>Sgot</code>,{' '}
              <code>TP</code>, <code>ALB</code>, and <code>A/G Ratio</code>.
            </li>
            <li>
              <strong>Categorical branch (1 feature):</strong>{' '}
              <code>SimpleImputer(strategy=&quot;most_frequent&quot;)</code> followed by{' '}
              <code>OneHotEncoder(handle_unknown=&quot;ignore&quot;, sparse_output=False)</code> for{' '}
              <code>Gender</code> (<code>Male</code> / <code>Female</code>).
            </li>
          </ul>
        </article>

        <article className={`card ${styles.cardBlock}`}>
          <div className={styles.cardTitleRow}>
            <Cpu size={20} className={styles.icon} aria-hidden="true" />
            <h2>Classifier &amp; Inference Contract</h2>
          </div>
          <ul className={styles.list}>
            <li>
              <strong>Estimator:</strong> <code>RandomForestClassifier</code> predicting ILPD{' '}
              <code>Selector</code> classes <code>1</code> and <code>2</code>.
            </li>
            <li>
              <strong>API behavior:</strong> <code>POST /predict</code> returns only the integer
              class (<code>1</code> or <code>2</code>), its ILPD label string, and the research
              disclaimer message.
            </li>
            <li>
              <strong>No probabilities or SHAP in production:</strong> Probability outputs (
              <code>predict_proba</code>), risk percentages, and live SHAP explanations are
              intentionally excluded.
            </li>
          </ul>
        </article>
      </div>

      <section aria-labelledby="notebook-metrics-heading" className={styles.section}>
        <h2 id="notebook-metrics-heading">Exploration Notebook Comparison (80/20 Stratified Split)</h2>
        <div
          tabIndex={0}
          role="region"
          aria-labelledby="metrics-table-caption"
          className="table-wrapper"
        >
          <table className="data-table">
            <caption id="metrics-table-caption">
              Verified test-split metrics recorded in 01_data_exploration.ipynb (114 test records,
              random_state=42, pos_label=1)
            </caption>
            <thead>
              <tr>
                <th scope="col">Model (Notebook Cell 47)</th>
                <th scope="col">Accuracy</th>
                <th scope="col">Precision (Class 1)</th>
                <th scope="col">Recall (Class 1)</th>
                <th scope="col">F1 Score (Class 1)</th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <th scope="row">Logistic Regression</th>
                <td>0.7544</td>
                <td>0.7624</td>
                <td>0.9506</td>
                <td>0.8462</td>
              </tr>
              <tr>
                <th scope="row">Decision Tree (balanced)</th>
                <td>0.6491</td>
                <td>0.8060</td>
                <td>0.6667</td>
                <td>0.7297</td>
              </tr>
              <tr>
                <th scope="row">Random Forest (100 trees, balanced)</th>
                <td>0.6754</td>
                <td>0.7340</td>
                <td>0.8519</td>
                <td>0.7886</td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>

      <StatusAlert variant="info" title="Artifact &amp; Evaluation Transparency Note">
        <div className={styles.alertStack}>
          <p>
            <GitBranch size={16} className={styles.inlineIcon} aria-hidden="true" />{' '}
            <code>01_data_exploration.ipynb</code> exported separate preprocessing and model
            objects, whereas <code>models/liver_disease_pipeline.pkl</code> is a combined{' '}
            <code>Pipeline</code> artifact whose standalone training notebook is not stored in this
            repository.
          </p>
          <p>
            <ShieldAlert size={16} className={styles.inlineIcon} aria-hidden="true" /> ROC-AUC,
            cross-validation scores, and a Random Forest confusion matrix were not recorded in the
            exported exploration notebook and are therefore not claimed here.
          </p>
        </div>
      </StatusAlert>
    </div>
  );
}
