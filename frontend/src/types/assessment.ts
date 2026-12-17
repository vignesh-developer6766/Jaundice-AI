export type GenderOption = 'Male' | 'Female';

/**
 * Exact request payload expected by FastAPI POST /predict (PatientData in app/main.py).
 * Note: "alkaline_phosphotase" intentionally matches the backend schema spelling.
 */
export interface PatientDataPayload {
  age: number;
  gender: GenderOption;
  total_bilirubin: number;
  direct_bilirubin: number;
  alkaline_phosphotase: number;
  sgpt: number;
  sgot: number;
  total_proteins: number;
  albumin: number;
  ag_ratio: number;
}

/**
 * Controlled form state stored as strings so users can edit freely without number-input jumps.
 */
export interface PatientFormValues {
  age: string;
  gender: '' | GenderOption;
  total_bilirubin: string;
  direct_bilirubin: string;
  alkaline_phosphotase: string;
  sgpt: string;
  sgot: string;
  total_proteins: string;
  albumin: string;
  ag_ratio: string;
}

export type PatientFieldKey = keyof PatientFormValues;

export type FormValidationErrors = Partial<Record<PatientFieldKey, string>>;

/**
 * Exact prediction-only JSON shape returned by FastAPI POST /predict.
 * No probabilities, confidence scores, or SHAP values are included.
 */
export interface PredictionApiResponse {
  project: string;
  prediction: 1 | 2;
  result: string;
  message: string;
}

export interface AssessmentRecord {
  payload: PatientDataPayload;
  response: PredictionApiResponse;
  submittedAtIso: string;
}
