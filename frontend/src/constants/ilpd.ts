import type { PatientFieldKey, PatientFormValues } from '../types/assessment';

export const SCIENTIFIC_DISCLAIMER =
  'For educational and research purposes only. This experimental ILPD prediction is not a medical diagnosis. Consult a qualified healthcare professional.';

export interface IlpdFeatureSpec {
  formKey: PatientFieldKey;
  datasetColumn: string;
  label: string;
  shortName: string;
  unit: string;
  inputType: 'integer' | 'decimal' | 'gender';
  helperText: string;
  placeholder: string;
  step?: string;
}

/**
 * Verified 10 input features from UCI ILPD (id=225) and app/main.py PatientData.
 * Clinical reference ranges are intentionally omitted.
 */
export const ILPD_FEATURES: readonly IlpdFeatureSpec[] = [
  {
    formKey: 'age',
    datasetColumn: 'Age',
    label: 'Patient Age',
    shortName: 'Age',
    unit: 'years',
    inputType: 'integer',
    helperText: 'Whole number from 1 to 120 years.',
    placeholder: 'e.g. 45',
    step: '1',
  },
  {
    formKey: 'gender',
    datasetColumn: 'Gender',
    label: 'Biological Sex (ILPD Gender)',
    shortName: 'Gender',
    unit: 'category',
    inputType: 'gender',
    helperText: 'Select Male or Female as encoded in the ILPD dataset.',
    placeholder: 'Select gender',
  },
  {
    formKey: 'total_bilirubin',
    datasetColumn: 'TB',
    label: 'Total Bilirubin (TB)',
    shortName: 'TB',
    unit: 'mg/dL',
    inputType: 'decimal',
    helperText: 'Non-negative numeric laboratory value in mg/dL.',
    placeholder: 'e.g. 1.2',
    step: '0.1',
  },
  {
    formKey: 'direct_bilirubin',
    datasetColumn: 'DB',
    label: 'Direct Bilirubin (DB)',
    shortName: 'DB',
    unit: 'mg/dL',
    inputType: 'decimal',
    helperText: 'Non-negative numeric laboratory value in mg/dL.',
    placeholder: 'e.g. 0.4',
    step: '0.1',
  },
  {
    formKey: 'alkaline_phosphotase',
    datasetColumn: 'Alkphos',
    label: 'Alkaline Phosphatase (Alkphos)',
    shortName: 'Alkphos',
    unit: 'IU/L',
    inputType: 'decimal',
    helperText: 'Non-negative numeric enzyme value in IU/L.',
    placeholder: 'e.g. 190',
    step: '1',
  },
  {
    formKey: 'sgpt',
    datasetColumn: 'Sgpt',
    label: 'Alamine Aminotransferase (Sgpt / ALT)',
    shortName: 'Sgpt',
    unit: 'IU/L',
    inputType: 'decimal',
    helperText: 'Non-negative numeric enzyme value in IU/L.',
    placeholder: 'e.g. 32',
    step: '1',
  },
  {
    formKey: 'sgot',
    datasetColumn: 'Sgot',
    label: 'Aspartate Aminotransferase (Sgot / AST)',
    shortName: 'Sgot',
    unit: 'IU/L',
    inputType: 'decimal',
    helperText: 'Non-negative numeric enzyme value in IU/L.',
    placeholder: 'e.g. 40',
    step: '1',
  },
  {
    formKey: 'total_proteins',
    datasetColumn: 'TP',
    label: 'Total Proteins (TP)',
    shortName: 'TP',
    unit: 'g/dL',
    inputType: 'decimal',
    helperText: 'Non-negative numeric serum protein value in g/dL.',
    placeholder: 'e.g. 6.8',
    step: '0.1',
  },
  {
    formKey: 'albumin',
    datasetColumn: 'ALB',
    label: 'Albumin (ALB)',
    shortName: 'ALB',
    unit: 'g/dL',
    inputType: 'decimal',
    helperText: 'Non-negative numeric albumin value in g/dL.',
    placeholder: 'e.g. 3.4',
    step: '0.1',
  },
  {
    formKey: 'ag_ratio',
    datasetColumn: 'A/G Ratio',
    label: 'Albumin and Globulin Ratio (A/G Ratio)',
    shortName: 'A/G Ratio',
    unit: 'ratio',
    inputType: 'decimal',
    helperText: 'Non-negative numeric ratio.',
    placeholder: 'e.g. 0.95',
    step: '0.01',
  },
] as const;

export const INITIAL_FORM_VALUES: PatientFormValues = {
  age: '',
  gender: '',
  total_bilirubin: '',
  direct_bilirubin: '',
  alkaline_phosphotase: '',
  sgpt: '',
  sgot: '',
  total_proteins: '',
  albumin: '',
  ag_ratio: '',
};

/**
 * Synthetic values strictly for UI form testing (not real patient data).
 */
export const SYNTHETIC_TEST_FORM_VALUES: PatientFormValues = {
  age: '52',
  gender: 'Male',
  total_bilirubin: '3.4',
  direct_bilirubin: '1.6',
  alkaline_phosphotase: '280',
  sgpt: '78',
  sgot: '92',
  total_proteins: '6.2',
  albumin: '2.9',
  ag_ratio: '0.88',
};

export const ILPD_DATASET_FACTS = {
  sourceName: 'Indian Liver Patient Dataset (ILPD) — UCI ML Repository (ID: 225)',
  rawRows: 583,
  rawColumns: 11,
  duplicateRowsRemoved: 13,
  deduplicatedRows: 570,
  missingValuesCount: 4,
  missingValuesColumn: 'A/G Ratio',
  selector1BeforeDedup: 416,
  selector2BeforeDedup: 167,
  selector1AfterDedup: 406,
  selector2AfterDedup: 164,
  trainRows: 456,
  testRows: 114,
  randomState: 42,
} as const;
