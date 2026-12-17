import type {
  FormValidationErrors,
  GenderOption,
  PatientDataPayload,
  PatientFieldKey,
  PatientFormValues,
} from '../types/assessment';

const NUMERIC_LAB_LABELS: Record<
  Exclude<PatientFieldKey, 'age' | 'gender'>,
  string
> = {
  total_bilirubin: 'Total Bilirubin (TB)',
  direct_bilirubin: 'Direct Bilirubin (DB)',
  alkaline_phosphotase: 'Alkaline Phosphatase (Alkphos)',
  sgpt: 'Alamine Aminotransferase (Sgpt)',
  sgot: 'Aspartate Aminotransferase (Sgot)',
  total_proteins: 'Total Proteins (TP)',
  albumin: 'Albumin (ALB)',
  ag_ratio: 'A/G Ratio',
};

export function validateSingleField(
  field: PatientFieldKey,
  rawValue: string
): string | undefined {
  const trimmed = rawValue.trim();

  if (field === 'gender') {
    if (trimmed !== 'Male' && trimmed !== 'Female') {
      return 'Please select Male or Female.';
    }
    return undefined;
  }

  if (trimmed === '') {
    if (field === 'age') {
      return 'Patient Age is required.';
    }
    return `${NUMERIC_LAB_LABELS[field]} is required.`;
  }

  const parsed = Number(trimmed);

  if (!Number.isFinite(parsed)) {
    return 'Please enter a valid finite number.';
  }

  if (field === 'age') {
    if (!Number.isInteger(parsed)) {
      return 'Age must be a whole number (integer).';
    }
    if (parsed < 1 || parsed > 120) {
      return 'Age must be between 1 and 120 years.';
    }
    return undefined;
  }

  if (parsed < 0) {
    return `${NUMERIC_LAB_LABELS[field]} cannot be negative.`;
  }

  return undefined;
}

export function validatePatientForm(values: PatientFormValues): {
  errors: FormValidationErrors;
  payload: PatientDataPayload | null;
} {
  const errors: FormValidationErrors = {};
  const keys = Object.keys(values) as PatientFieldKey[];

  for (const key of keys) {
    const error = validateSingleField(key, values[key]);
    if (error) {
      errors[key] = error;
    }
  }

  if (Object.keys(errors).length > 0) {
    return { errors, payload: null };
  }

  const payload: PatientDataPayload = {
    age: Number(values.age.trim()),
    gender: values.gender as GenderOption,
    total_bilirubin: Number(values.total_bilirubin.trim()),
    direct_bilirubin: Number(values.direct_bilirubin.trim()),
    alkaline_phosphotase: Number(values.alkaline_phosphotase.trim()),
    sgpt: Number(values.sgpt.trim()),
    sgot: Number(values.sgot.trim()),
    total_proteins: Number(values.total_proteins.trim()),
    albumin: Number(values.albumin.trim()),
    ag_ratio: Number(values.ag_ratio.trim()),
  };

  return { errors, payload };
}
