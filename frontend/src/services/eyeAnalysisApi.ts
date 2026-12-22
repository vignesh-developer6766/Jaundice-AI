import type { EyeAnalysisResponse, EyeAnalysisStatusResponse } from '../types/research';
import { getNormalizedBaseUrl, isApiBaseConfigured, requestJson } from './api.ts';

export async function fetchEyeAnalysisStatus(
  signal?: AbortSignal,
  baseUrlOverride?: string
): Promise<EyeAnalysisStatusResponse> {
  return requestJson<EyeAnalysisStatusResponse>('/api/v1/eye-analysis/status', {
    signal,
    baseUrlOverride,
  });
}

export async function uploadEyeImageForAnalysis(
  file: File,
  baseUrlOverride?: string
): Promise<EyeAnalysisResponse> {
  if (!isApiBaseConfigured(baseUrlOverride)) {
    throw new Error('VITE_API_BASE_URL is not configured.');
  }

  const form = new FormData();
  form.append('file', file);

  const response = await fetch(
    `${getNormalizedBaseUrl(baseUrlOverride)}/api/v1/eye-analysis`,
    {
      method: 'POST',
      body: form,
    }
  );

  let parsed: unknown = null;
  try {
    parsed = await response.json();
  } catch {
    parsed = null;
  }

  if (!response.ok) {
    const detail =
      parsed && typeof parsed === 'object' && 'detail' in parsed
        ? String((parsed as { detail: unknown }).detail)
        : `Image analysis failed with HTTP ${response.status}.`;
    throw new Error(detail);
  }

  return parsed as EyeAnalysisResponse;
}
