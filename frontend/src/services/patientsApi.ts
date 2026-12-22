import type { PatientDataPayload } from '../types/assessment';
import type {
  ModelKey,
  PatientHistoryResponse,
  PatientSummary,
  SavedAssessment,
} from '../types/research';
import { buildQueryString, getNormalizedBaseUrl, requestJson } from './api.ts';

export async function listPatients(
  token: string,
  search?: string,
  signal?: AbortSignal,
  baseUrlOverride?: string
): Promise<PatientSummary[]> {
  const query = buildQueryString({ search });
  return requestJson<PatientSummary[]>(`/api/v1/patients${query}`, {
    token,
    signal,
    baseUrlOverride,
  });
}

export async function createPatient(
  token: string,
  payload: {
    patient_code: string;
    display_label: string;
    age?: number | null;
    gender?: string | null;
    notes?: string | null;
  },
  baseUrlOverride?: string
): Promise<PatientSummary> {
  return requestJson<PatientSummary>('/api/v1/patients', {
    method: 'POST',
    body: payload,
    token,
    baseUrlOverride,
  });
}

export async function recordPatientAssessment(
  token: string,
  patientId: number,
  payload: PatientDataPayload,
  modelKey: ModelKey = 'hybrid_ensemble',
  baseUrlOverride?: string
): Promise<SavedAssessment> {
  return requestJson<SavedAssessment>(`/api/v1/patients/${patientId}/assessments`, {
    method: 'POST',
    body: { ...payload, model_key: modelKey },
    token,
    baseUrlOverride,
  });
}

export async function fetchPatientHistory(
  token: string,
  patientId: number,
  signal?: AbortSignal,
  baseUrlOverride?: string
): Promise<PatientHistoryResponse> {
  return requestJson<PatientHistoryResponse>(`/api/v1/patients/${patientId}/history`, {
    token,
    signal,
    baseUrlOverride,
  });
}

export async function fetchPatientCsvText(
  token: string,
  patientId: number,
  baseUrlOverride?: string
): Promise<string> {
  const base = getNormalizedBaseUrl(baseUrlOverride);
  const res = await fetch(`${base}/api/v1/patients/${patientId}/export.csv`, {
    headers: {
      Authorization: `Bearer ${token}`,
      Accept: 'text/csv',
    },
  });
  if (!res.ok) {
    throw new Error(`CSV export failed with HTTP ${res.status}.`);
  }
  return res.text();
}
