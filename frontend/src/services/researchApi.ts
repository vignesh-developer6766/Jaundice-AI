import type { PatientDataPayload } from '../types/assessment';
import type {
  ModelKey,
  ModelMetricsResponse,
  ModelStatusResponse,
  V1ExplainResponse,
  V1GlobalExplainResponse,
  V1HealthResponse,
  V1PredictionResponse,
} from '../types/research';
import { buildQueryString, requestJson } from './api.ts';

export async function checkV1Health(
  signal?: AbortSignal,
  baseUrlOverride?: string
): Promise<V1HealthResponse> {
  return requestJson<V1HealthResponse>('/api/v1/health', {
    signal,
    baseUrlOverride,
    timeoutMs: 45000,
  });
}

export async function submitV1Prediction(
  payload: PatientDataPayload,
  modelKey: ModelKey = 'hybrid_ensemble',
  signal?: AbortSignal,
  baseUrlOverride?: string
): Promise<V1PredictionResponse> {
  const query = buildQueryString({ model_key: modelKey });
  return requestJson<V1PredictionResponse>(`/api/v1/predict${query}`, {
    method: 'POST',
    body: payload,
    signal,
    baseUrlOverride,
  });
}

export async function fetchModelMetrics(
  signal?: AbortSignal,
  baseUrlOverride?: string
): Promise<ModelMetricsResponse> {
  return requestJson<ModelMetricsResponse>('/api/v1/models/metrics', {
    signal,
    baseUrlOverride,
  });
}

export async function fetchModelStatus(
  signal?: AbortSignal,
  baseUrlOverride?: string
): Promise<ModelStatusResponse> {
  return requestJson<ModelStatusResponse>('/api/v1/models/status', {
    signal,
    baseUrlOverride,
  });
}

export async function submitShapExplanation(
  payload: PatientDataPayload,
  signal?: AbortSignal,
  baseUrlOverride?: string
): Promise<V1ExplainResponse> {
  return requestJson<V1ExplainResponse>('/api/v1/explain', {
    method: 'POST',
    body: payload,
    signal,
    baseUrlOverride,
    timeoutMs: 45000,
  });
}

export async function fetchGlobalShapSummary(
  signal?: AbortSignal,
  baseUrlOverride?: string
): Promise<V1GlobalExplainResponse> {
  return requestJson<V1GlobalExplainResponse>('/api/v1/explain/global', {
    signal,
    baseUrlOverride,
  });
}
