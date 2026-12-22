import { useEffect, useRef, useState } from 'react';
import type { FormEvent } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  AlertCircle,
  Beaker,
  Loader2,
  RefreshCw,
  RotateCcw,
  Send,
} from 'lucide-react';
import { DisclaimerBanner } from '../components/common/DisclaimerBanner';
import { PageHeader } from '../components/common/PageHeader';
import { StatusAlert } from '../components/common/StatusAlert';
import {
  ILPD_FEATURES,
  SYNTHETIC_TEST_FORM_VALUES,
} from '../constants/ilpd';
import type { IlpdFeatureSpec } from '../constants/ilpd';
import { useAssessment } from '../context/useAssessment';
import type { ApiClientError } from '../services/api';
import { listPatients, recordPatientAssessment } from '../services/patientsApi';
import { submitShapExplanation, submitV1Prediction } from '../services/researchApi';
import { MODEL_OPTIONS } from '../types/research';
import type { ModelKey, PatientSummary } from '../types/research';
import type {
  FormValidationErrors,
  GenderOption,
  PatientFieldKey,
} from '../types/assessment';
import { validatePatientForm, validateSingleField } from '../utils/validation';
import styles from './AssessmentPage.module.css';

const DEMOGRAPHIC_KEYS: PatientFieldKey[] = ['age', 'gender'];
const BILIRUBIN_ENZYME_KEYS: PatientFieldKey[] = [
  'total_bilirubin',
  'direct_bilirubin',
  'alkaline_phosphotase',
  'sgpt',
  'sgot',
];
const PROTEIN_KEYS: PatientFieldKey[] = ['total_proteins', 'albumin', 'ag_ratio'];

const FEATURE_BY_KEY: Record<PatientFieldKey, IlpdFeatureSpec> = ILPD_FEATURES.reduce(
  (acc, item) => {
    acc[item.formKey] = item;
    return acc;
  },
  {} as Record<PatientFieldKey, IlpdFeatureSpec>
);

export function AssessmentPage() {
  const navigate = useNavigate();
  const {
    formValues,
    setFormValues,
    selectedModelKey,
    setSelectedModelKey,
    setLatestAssessment,
    setLatestResearchAssessment,
    clearAllAssessmentData,
    backendHealth,
    isCheckingHealth,
    refreshHealth,
    authToken,
  } = useAssessment();

  const [patientsList, setPatientsList] = useState<PatientSummary[]>([]);
  const [selectedPatientId, setSelectedPatientId] = useState<string>('');

  useEffect(() => {
    if (!authToken) return;
    const controller = new AbortController();
    listPatients(authToken, undefined, controller.signal)
      .then((list) => setPatientsList(list))
      .catch(() => setPatientsList([]));
    return () => controller.abort();
  }, [authToken]);

  const [touched, setTouched] = useState<Partial<Record<PatientFieldKey, boolean>>>({});
  const [errors, setErrors] = useState<FormValidationErrors>({});
  const [submitAttempted, setSubmitAttempted] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [apiFeedback, setApiFeedback] = useState<{
    variant: 'error' | 'info' | 'success';
    title: string;
    message: string;
    retryable?: boolean;
  } | null>(null);

  const errorSummaryRef = useRef<HTMLDivElement | null>(null);

  const handleFieldChange = (field: PatientFieldKey, value: string) => {
    setFormValues((prev) => ({ ...prev, [field]: value }));
    setApiFeedback(null);

    if (touched[field] || submitAttempted) {
      const nextError = validateSingleField(field, value);
      setErrors((prev) => {
        const copy = { ...prev };
        if (nextError) {
          copy[field] = nextError;
        } else {
          delete copy[field];
        }
        return copy;
      });
    }
  };

  const handleFieldBlur = (field: PatientFieldKey) => {
    setTouched((prev) => ({ ...prev, [field]: true }));
    const nextError = validateSingleField(field, formValues[field]);
    setErrors((prev) => {
      const copy = { ...prev };
      if (nextError) {
        copy[field] = nextError;
      } else {
        delete copy[field];
      }
      return copy;
    });
  };

  const handleLoadSyntheticSample = () => {
    setFormValues(SYNTHETIC_TEST_FORM_VALUES);
    setErrors({});
    setTouched({});
    setSubmitAttempted(false);
    setApiFeedback({
      variant: 'info',
      title: 'Synthetic Test Data Loaded',
      message:
        'Synthetic laboratory values have been filled for UI testing only. They do not represent a real patient.',
    });
  };

  const handleReset = () => {
    clearAllAssessmentData();
    setErrors({});
    setTouched({});
    setSubmitAttempted(false);
    setApiFeedback(null);
  };

  const submitValidatedForm = async () => {
    setSubmitAttempted(true);
    setApiFeedback(null);

    const { errors: validationErrors, payload } = validatePatientForm(formValues);

    if (!payload) {
      setErrors(validationErrors);
      const allTouched: Partial<Record<PatientFieldKey, boolean>> = {};
      for (const item of ILPD_FEATURES) {
        allTouched[item.formKey] = true;
      }
      setTouched(allTouched);
      setTimeout(() => {
        errorSummaryRef.current?.focus();
      }, 0);
      return;
    }

    setErrors({});
    setIsSubmitting(true);

    try {
      const [v1Response, shapOutcome] = await Promise.all([
        submitV1Prediction(payload, selectedModelKey),
        submitShapExplanation(payload)
          .then((data) => ({ data, error: null as string | null }))
          .catch((err: unknown) => ({
            data: null,
            error:
              typeof err === 'object' && err !== null && 'message' in err
                ? String((err as { message: unknown }).message)
                : 'SHAP attribution could not be computed for this request.',
          })),
      ]);

      if (authToken && selectedPatientId) {
        await recordPatientAssessment(
          authToken,
          Number(selectedPatientId),
          payload,
          selectedModelKey
        );
      }

      const submittedAtIso = v1Response.prediction_timestamp || new Date().toISOString();
      setLatestAssessment({
        payload,
        response: {
          project: v1Response.project,
          prediction: v1Response.predicted_class,
          result: v1Response.class_label,
          message: v1Response.disclaimer,
        },
        submittedAtIso,
      });
      setLatestResearchAssessment({
        payload,
        modelKey: selectedModelKey,
        v1Response,
        shapResponse: shapOutcome.data,
        shapErrorMessage: shapOutcome.error,
        submittedAtIso,
      });
      navigate('/results');
    } catch (err) {
      const requestError = err as ApiClientError;
      if (requestError?.kind === 'not-configured') {
        setApiFeedback({
          variant: 'info',
          title: 'Form Validated — Backend URL Not Configured',
          message: requestError.message,
          retryable: false,
        });
      } else {
        setApiFeedback({
          variant: 'error',
          title: 'Prediction Request Failed',
          message:
            requestError?.message ??
            'An unexpected error occurred while submitting the assessment.',
          retryable: Boolean(requestError?.retryable),
        });
      }
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleSubmit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    void submitValidatedForm();
  };

  const renderNumericField = (fieldKey: PatientFieldKey) => {
    const spec = FEATURE_BY_KEY[fieldKey];
    const errorMsg = errors[fieldKey];
    const showError = Boolean(errorMsg && (touched[fieldKey] || submitAttempted));
    const hintId = `${fieldKey}-hint`;
    const errorId = `${fieldKey}-error`;
    const describedBy = showError ? `${hintId} ${errorId}` : hintId;

    const fieldNumber = ILPD_FEATURES.findIndex((item) => item.formKey === fieldKey) + 1;

    return (
      <div key={fieldKey} className={styles.fieldGroup}>
        <label htmlFor={`field-${fieldKey}`} className={styles.label}>
          <span>
            {fieldNumber}. {spec.label}
          </span>
          <span className={styles.unitTag}>{spec.unit}</span>
        </label>
        <span id={hintId} className={styles.hint}>
          {spec.helperText}
        </span>
        <input
          id={`field-${fieldKey}`}
          name={fieldKey}
          type="text"
          inputMode="decimal"
          value={formValues[fieldKey]}
          onChange={(e) => handleFieldChange(fieldKey, e.target.value)}
          onBlur={() => handleFieldBlur(fieldKey)}
          placeholder={spec.placeholder}
          aria-required="true"
          aria-invalid={showError ? 'true' : 'false'}
          aria-describedby={describedBy}
          className={`${styles.input} ${showError ? styles.inputError : ''}`}
          autoComplete="off"
        />
        {showError ? (
          <p id={errorId} className={styles.errorText}>
            <AlertCircle size={15} aria-hidden="true" />
            <span>{errorMsg}</span>
          </p>
        ) : null}
      </div>
    );
  };

  const renderGenderField = () => {
    const errorMsg = errors.gender;
    const showError = Boolean(errorMsg && (touched.gender || submitAttempted));
    const hintId = 'gender-hint';
    const errorId = 'gender-error';

    return (
      <fieldset
        className={styles.radioFieldset}
        aria-describedby={showError ? `${hintId} ${errorId}` : hintId}
      >
        <legend className={styles.label}>
          <span>2. Biological Sex (ILPD Gender)</span>
          <span className={styles.unitTag}>required</span>
        </legend>
        <span id={hintId} className={styles.hint}>
          Select Male or Female as recorded in the ILPD dataset.
        </span>
        <div className={styles.radioRow}>
          {(['Male', 'Female'] as const satisfies readonly GenderOption[]).map((option) => (
            <label key={option} htmlFor={`gender-${option}`} className={styles.radioCard}>
              <input
                id={`gender-${option}`}
                type="radio"
                name="gender"
                value={option}
                checked={formValues.gender === option}
                onChange={(e) => {
                  setTouched((prev) => ({ ...prev, gender: true }));
                  handleFieldChange('gender', e.target.value);
                }}
                aria-invalid={showError ? 'true' : 'false'}
                className={styles.radioInput}
              />
              <span>{option}</span>
            </label>
          ))}
        </div>
        {showError ? (
          <p id={errorId} className={styles.errorText}>
            <AlertCircle size={15} aria-hidden="true" />
            <span>{errorMsg}</span>
          </p>
        ) : null}
      </fieldset>
    );
  };

  const errorEntries = Object.entries(errors) as [PatientFieldKey, string][];

  return (
    <div className={styles.page}>
      <PageHeader
        eyebrow="Laboratory Assessment"
        title="Patient Assessment Form"
        subtitle="Enter all 10 required ILPD features. Inputs remain strictly in active memory and are never stored."
        actions={
          <>
            <button
              type="button"
              className="btn btn-subtle"
              onClick={handleLoadSyntheticSample}
            >
              <Beaker size={17} aria-hidden="true" />
              Load Synthetic Sample
            </button>
            <button type="button" className="btn btn-secondary" onClick={handleReset}>
              <RotateCcw size={17} aria-hidden="true" />
              Clear Form
            </button>
          </>
        }
      />

      <DisclaimerBanner compact />

      {submitAttempted && errorEntries.length > 0 ? (
        <div
          ref={errorSummaryRef}
          tabIndex={-1}
          role="alert"
          className={styles.errorSummary}
        >
          <StatusAlert
            variant="error"
            title={`Please fix ${errorEntries.length} validation ${
              errorEntries.length === 1 ? 'issue' : 'issues'
            } before submitting`}
          >
            <ul className={styles.errorSummaryList}>
              {errorEntries.map(([key, msg]) => (
                <li key={key}>
                  <a
                    href={key === 'gender' ? '#gender-Male' : `#field-${key}`}
                    onClick={(e) => {
                      e.preventDefault();
                      const target = document.getElementById(
                        key === 'gender' ? 'gender-Male' : `field-${key}`
                      );
                      target?.focus();
                    }}
                  >
                    {msg}
                  </a>
                </li>
              ))}
            </ul>
          </StatusAlert>
        </div>
      ) : null}

      {backendHealth.state === 'model-unavailable' ||
      backendHealth.state === 'unreachable' ||
      backendHealth.state === 'error' ? (
        <StatusAlert
          variant="error"
          title={
            backendHealth.state === 'model-unavailable'
              ? 'ML Model Unavailable on Backend'
              : 'FastAPI Backend Unreachable'
          }
        >
          <p>{backendHealth.message}</p>
          <div className={styles.alertActions}>
            <button
              type="button"
              className="btn btn-secondary"
              onClick={() => void refreshHealth()}
              disabled={isCheckingHealth}
            >
              <RefreshCw size={16} aria-hidden="true" />
              {isCheckingHealth ? 'Checking...' : 'Retry Health Check'}
            </button>
          </div>
        </StatusAlert>
      ) : null}

      {apiFeedback ? (
        <StatusAlert variant={apiFeedback.variant} title={apiFeedback.title}>
          <p>{apiFeedback.message}</p>
          {apiFeedback.retryable ? (
            <div className={styles.alertActions}>
              <button
                type="button"
                className="btn btn-secondary"
                onClick={() => void submitValidatedForm()}
                disabled={isSubmitting}
              >
                <RefreshCw size={16} aria-hidden="true" />
                Retry Submission
              </button>
            </div>
          ) : null}
        </StatusAlert>
      ) : null}

      <form
        noValidate
        onSubmit={handleSubmit}
        aria-labelledby="page-title"
        className={styles.formLayout}
      >
        <fieldset className={`card ${styles.sectionFieldset}`}>
          <legend className={styles.sectionLegend}>0. Select Trained Pipeline</legend>
          <div className={styles.modelRadioRow}>
            {MODEL_OPTIONS.map((option) => (
              <label key={option.key} htmlFor={`model-${option.key}`} className={styles.radioCard}>
                <input
                  id={`model-${option.key}`}
                  type="radio"
                  name="model_key"
                  value={option.key}
                  checked={selectedModelKey === option.key}
                  onChange={() => setSelectedModelKey(option.key as ModelKey)}
                  className={styles.radioInput}
                />
                <span>
                  <strong>{option.label}</strong>
                  <span style={{ display: 'block', fontSize: '0.75rem', color: 'var(--color-text-muted)' }}>
                    {option.subtitle}
                  </span>
                </span>
              </label>
            ))}
          </div>
        </fieldset>

        <fieldset className={`card ${styles.sectionFieldset}`}>
          <legend className={styles.sectionLegend}>1. Patient Demographics</legend>
          <div className={styles.fieldsGrid}>
            {DEMOGRAPHIC_KEYS.map((key) =>
              key === 'gender' ? <div key={key}>{renderGenderField()}</div> : renderNumericField(key)
            )}
          </div>
        </fieldset>

        <fieldset className={`card ${styles.sectionFieldset}`}>
          <legend className={styles.sectionLegend}>2. Bilirubin &amp; Liver Enzymes</legend>
          <div className={styles.fieldsGrid}>
            {BILIRUBIN_ENZYME_KEYS.map((key) => renderNumericField(key))}
          </div>
        </fieldset>

        <fieldset className={`card ${styles.sectionFieldset}`}>
          <legend className={styles.sectionLegend}>3. Serum Proteins &amp; Ratio</legend>
          <div className={styles.fieldsGrid}>
            {PROTEIN_KEYS.map((key) => renderNumericField(key))}
          </div>
        </fieldset>

        {authToken && patientsList.length > 0 ? (
          <fieldset className={`card ${styles.sectionFieldset}`}>
            <legend className={styles.sectionLegend}>
              4. Optional: Save Assessment to Coded Patient History
            </legend>
            <div className={styles.fieldGroup}>
              <label htmlFor="save-patient-select" className={styles.label}>
                <span>Coded Patient Profile</span>
                <span className={styles.unitTag}>optional</span>
              </label>
              <span id="save-patient-hint" className={styles.hint}>
                Leave unselected to keep inputs in anonymous browser memory only.
              </span>
              <select
                id="save-patient-select"
                aria-describedby="save-patient-hint"
                className={styles.input}
                value={selectedPatientId}
                onChange={(e) => setSelectedPatientId(e.target.value)}
              >
                <option value="">Anonymous memory-only session (do not save)</option>
                {patientsList.map((pat) => (
                  <option key={pat.id} value={String(pat.id)}>
                    {pat.patient_code} — {pat.display_label}
                  </option>
                ))}
              </select>
            </div>
          </fieldset>
        ) : null}

        <div className={`card ${styles.submitBar}`}>
          <p className={styles.privacyReminder}>
            Privacy check: values are validated locally and never written to browser storage or
            analytics.
          </p>
          <div className={styles.submitActions}>
            <button
              type="button"
              className="btn btn-secondary"
              onClick={handleReset}
              disabled={isSubmitting}
            >
              <RotateCcw size={17} aria-hidden="true" />
              Reset Inputs
            </button>
            <button type="submit" className="btn btn-primary" disabled={isSubmitting}>
              {isSubmitting ? (
                <>
                  <Loader2 size={18} className={styles.spinner} aria-hidden="true" />
                  Validating &amp; Submitting...
                </>
              ) : (
                <>
                  <Send size={17} aria-hidden="true" />
                  Run Experimental Assessment
                </>
              )}
            </button>
          </div>
        </div>
      </form>
    </div>
  );
}
