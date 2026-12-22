import type { PatientDataPayload } from '../types/assessment';
import type { ModelKey, ShapContributionItem } from '../types/research';
import { getNormalizedBaseUrl, isApiBaseConfigured } from './api.ts';

export interface DownloadPdfReportParams {
  patient_inputs?: PatientDataPayload;
  assessment_id?: number;
  model_key?: ModelKey;
  include_shap?: boolean;
  shap_contributions?: ShapContributionItem[] | null;
  patient_code?: string;
  eye_analysis_summary?: string;
  notes?: string;
  token?: string | null;
  baseUrlOverride?: string;
}

export async function generateResearchPdfBlob(
  params: DownloadPdfReportParams
): Promise<{ blob: Blob; filename: string; reportId: string | null }> {
  if (!isApiBaseConfigured(params.baseUrlOverride)) {
    throw new Error('VITE_API_BASE_URL is not configured.');
  }

  const url = `${getNormalizedBaseUrl(params.baseUrlOverride)}/api/v1/reports/generate`;
  const response = await fetch(url, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      Accept: 'application/pdf',
      ...(params.token ? { Authorization: `Bearer ${params.token}` } : {}),
    },
    body: JSON.stringify({
      patient_inputs: params.patient_inputs,
      assessment_id: params.assessment_id,
      model_key: params.model_key ?? 'hybrid_ensemble',
      include_shap: params.include_shap ?? true,
      shap_contributions: params.shap_contributions ?? null,
      patient_code: params.patient_code || null,
      eye_analysis_summary: params.eye_analysis_summary || null,
      notes: params.notes || null,
    }),
  });

  if (!response.ok) {
    throw new Error(`PDF generation failed with HTTP ${response.status}.`);
  }

  const blob = await response.blob();
  const reportId = response.headers.get('X-Report-Id');
  const cd = response.headers.get('Content-Disposition') ?? '';
  const match = /filename="([^"]+)"/.exec(cd);
  const filename = match?.[1] ?? `jaundice_ai_report_${reportId?.slice(0, 8) ?? 'export'}.pdf`;
  return { blob, filename, reportId };
}
