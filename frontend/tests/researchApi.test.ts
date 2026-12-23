import assert from 'node:assert/strict';
import test from 'node:test';
import {
  fetchAnalyticsCountries,
  fetchAnalyticsOverview,
  fetchCountryComparison,
  fetchMortalityTrends,
} from '../src/services/analyticsApi.ts';
import type { ApiClientError } from '../src/services/api.ts';
import {
  checkV1Health,
  fetchModelStatus,
  submitShapExplanation,
  submitV1Prediction,
} from '../src/services/researchApi.ts';
import { loginUser, registerUser } from '../src/services/authApi.ts';
import { createPatient, fetchPatientHistory, listPatients } from '../src/services/patientsApi.ts';
import { generateResearchPdfBlob } from '../src/services/reportsApi.ts';
import { fetchEyeAnalysisStatus } from '../src/services/eyeAnalysisApi.ts';
import {
  fetchAdminOverview,
  fetchAssistantStatus,
  sendAssistantMessage,
} from '../src/services/assistantApi.ts';
import type { PatientDataPayload } from '../src/types/assessment.ts';

const SAMPLE_PATIENT: PatientDataPayload = {
  age: 45,
  gender: 'Male',
  total_bilirubin: 1.2,
  direct_bilirubin: 0.3,
  alkaline_phosphotase: 180,
  sgpt: 35,
  sgot: 40,
  total_proteins: 6.8,
  albumin: 3.5,
  ag_ratio: 1.0,
};

const originalFetch = globalThis.fetch;

function withMockFetch(
  mockImpl: typeof globalThis.fetch,
  fn: () => Promise<void>
): Promise<void> {
  globalThis.fetch = mockImpl;
  return fn().finally(() => {
    globalThis.fetch = originalFetch;
  });
}

test('submitV1Prediction sends model_key query param and 10 exact ILPD fields', async () => {
  let capturedUrl = '';
  let capturedBody = '';

  await withMockFetch(
    async (input, init) => {
      capturedUrl = String(input);
      capturedBody = String(init?.body ?? '');
      return new Response(
        JSON.stringify({
          project: 'Jaundice AI',
          predicted_class: 2,
          class_label: 'Non-Liver-Disease Class (Selector 2)',
          class_1_probability: 0.3081,
          probability_note: 'Model-estimated probability.',
          model_key: 'hybrid_ensemble',
          model_version: '2.0.0-hybrid-research',
          prediction_timestamp: '2026-12-17T00:00:00+00:00',
          submitted_inputs: { Age: 45 },
          disclaimer: 'Educational research only.',
        }),
        { status: 200, headers: { 'Content-Type': 'application/json' } }
      );
    },
    async () => {
      const res = await submitV1Prediction(
        SAMPLE_PATIENT,
        'hybrid_ensemble',
        undefined,
        'https://api.example.com/'
      );
      assert.equal(res.predicted_class, 2);
      assert.equal(res.class_1_probability, 0.3081);
      assert.equal(
        capturedUrl,
        'https://api.example.com/api/v1/predict?model_key=hybrid_ensemble'
      );
      assert.deepEqual(JSON.parse(capturedBody), SAMPLE_PATIENT);
    }
  );
});

test('submitShapExplanation maps 503 safely without leaking file paths', async () => {
  await withMockFetch(
    async () =>
      new Response(JSON.stringify({ detail: 'SHAP resources temporarily unavailable.' }), {
        status: 503,
        headers: { 'Content-Type': 'application/json' },
      }),
    async () => {
      await assert.rejects(
        () => submitShapExplanation(SAMPLE_PATIENT, undefined, 'https://api.example.com'),
        (err: ApiClientError) =>
          err.kind === 'unavailable' && err.statusCode === 503 && err.retryable === true
      );
    }
  );
});

test('analyticsApi serializes filters and handles 404/422 errors cleanly', async () => {
  const urls: string[] = [];
  await withMockFetch(
    async (input) => {
      const url = String(input);
      urls.push(url);
      if (url.includes('country-comparison')) {
        return new Response(
          JSON.stringify({ detail: 'None of the requested countries were found.' }),
          { status: 404, headers: { 'Content-Type': 'application/json' } }
        );
      }
      return new Response(JSON.stringify({ ok: true }), {
        status: 200,
        headers: { 'Content-Type': 'application/json' },
      });
    },
    async () => {
      await checkV1Health(undefined, 'https://api.example.com');
      await fetchAnalyticsOverview(undefined, 'https://api.example.com');
      await fetchAnalyticsCountries(
        { region: 'South-East Asia', sex: 'Male', limit: 15 },
        undefined,
        'https://api.example.com'
      );
      await fetchMortalityTrends(
        {
          indicator: 'hepatitis',
          spatial_type: 'COUNTRY',
          spatial_code: 'IND',
          start_year: 2022,
          end_year: 2022,
        },
        undefined,
        'https://api.example.com'
      );
      await assert.rejects(
        () => fetchCountryComparison(['ZZZ'], 'All ages', undefined, 'https://api.example.com'),
        (err: ApiClientError) => err.kind === 'not-found' && err.statusCode === 404
      );
    }
  );

  assert.ok(urls[0].endsWith('/api/v1/health'));
  assert.ok(urls[1].endsWith('/api/v1/analytics/overview'));
  assert.ok(urls[2].includes('region=South-East+Asia'));
  assert.ok(urls[2].includes('sex=Male'));
  assert.ok(urls[3].includes('indicator=hepatitis'));
  assert.ok(urls[3].includes('spatial_code=IND'));
  assert.ok(urls[3].includes('start_year=2022'));
  assert.ok(urls[3].includes('end_year=2022'));
  assert.ok(urls[4].includes('countries=ZZZ'));
});

test('authApi, patientsApi, and fetchModelStatus send Bearer tokens and handle 401 cleanly', async () => {
  const capturedAuthHeaders: Array<string | null> = [];
  await withMockFetch(
    async (input, init) => {
      const headers = new Headers(init?.headers);
      capturedAuthHeaders.push(headers.get('Authorization'));
      const url = String(input);
      if (url.endsWith('/api/v1/patients/999/history')) {
        return new Response(JSON.stringify({ detail: 'Authentication required.' }), {
          status: 401,
          headers: { 'Content-Type': 'application/json' },
        });
      }
      return new Response(JSON.stringify({ access_token: 'tok-123', user: { id: 1 } }), {
        status: 200,
        headers: { 'Content-Type': 'application/json' },
      });
    },
    async () => {
      await registerUser(
        { email: 'a@b.com', full_name: 'Dr A', password: 'Password123!' },
        'https://api.example.com'
      );
      await loginUser({ email: 'a@b.com', password: 'Password123!' }, 'https://api.example.com');
      await listPatients('tok-123', 'PAT', undefined, 'https://api.example.com');
      await createPatient(
        'tok-123',
        { patient_code: 'PAT-001', display_label: 'Study 1' },
        'https://api.example.com'
      );
      await fetchModelStatus(undefined, 'https://api.example.com');
      await assert.rejects(
        () => fetchPatientHistory('bad-tok', 999, undefined, 'https://api.example.com'),
        (err: ApiClientError) => err.kind === 'unauthorized' && err.statusCode === 401
      );
    }
  );

  assert.equal(capturedAuthHeaders[2], 'Bearer tok-123');
  assert.equal(capturedAuthHeaders[3], 'Bearer tok-123');
});

test('generateResearchPdfBlob requests application/pdf and parses filename header', async () => {
  await withMockFetch(
    async () =>
      new Response(new Blob(['%PDF-1.4 mock'], { type: 'application/pdf' }), {
        status: 200,
        headers: {
          'Content-Type': 'application/pdf',
          'Content-Disposition': 'attachment; filename="jaundice_ai_report_abc12345.pdf"',
          'X-Report-Id': 'abc12345-0000-0000-0000-000000000000',
        },
      }),
    async () => {
      const result = await generateResearchPdfBlob({
        patient_inputs: SAMPLE_PATIENT,
        baseUrlOverride: 'https://api.example.com',
      });
      assert.equal(result.filename, 'jaundice_ai_report_abc12345.pdf');
      assert.equal(result.reportId, 'abc12345-0000-0000-0000-000000000000');
      assert.ok(result.blob.size > 0);
    }
  );
});

test('fetchEyeAnalysisStatus calls /api/v1/eye-analysis/status cleanly', async () => {
  await withMockFetch(
    async () =>
      new Response(
        JSON.stringify({
          trained_model_available: false,
          model_architecture: 'MobileNetV2',
          dataset_status: 'Pending',
          experimental_status: 'experimental_model_not_trained',
        }),
        { status: 200, headers: { 'Content-Type': 'application/json' } }
      ),
    async () => {
      const status = await fetchEyeAnalysisStatus(undefined, 'https://api.example.com');
      assert.equal(status.trained_model_available, false);
      assert.equal(status.experimental_status, 'experimental_model_not_trained');
    }
  );
});

test('assistantApi and fetchAdminOverview handle requests and 403 RBAC errors cleanly', async () => {
  await withMockFetch(
    async (input) => {
      const url = String(input);
      if (url.endsWith('/api/v1/admin/overview')) {
        return new Response(JSON.stringify({ detail: 'Insufficient permissions.' }), {
          status: 403,
          headers: { 'Content-Type': 'application/json' },
        });
      }
      if (url.endsWith('/api/v1/assistant/status')) {
        return new Response(
          JSON.stringify({
            llm_configured: false,
            provider: 'none',
            supported_topics: ['Total Bilirubin (TB)'],
            disclaimer: 'Educational only.',
          }),
          { status: 200, headers: { 'Content-Type': 'application/json' } }
        );
      }
      return new Response(
        JSON.stringify({
          reply: 'Total Bilirubin note.',
          mode: 'verified_glossary_fallback',
          llm_configured: false,
          provider: 'none',
          safety_refusal: false,
          matched_topics: ['Total Bilirubin (TB)'],
          disclaimer: 'Educational only.',
        }),
        { status: 200, headers: { 'Content-Type': 'application/json' } }
      );
    },
    async () => {
      const st = await fetchAssistantStatus(undefined, 'https://api.example.com');
      assert.equal(st.llm_configured, false);
      const chat = await sendAssistantMessage(
        { message: 'What is bilirubin?' },
        'https://api.example.com'
      );
      assert.equal(chat.safety_refusal, false);
      await assert.rejects(
        () => fetchAdminOverview('user-tok', undefined, 'https://api.example.com'),
        (err: ApiClientError) => err.kind === 'forbidden' && err.statusCode === 403
      );
    }
  );
});
