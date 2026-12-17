import assert from 'node:assert/strict';
import test from 'node:test';
import {
  checkBackendHealth,
  submitAssessmentPrediction,
} from '../src/services/predictionApi.ts';
import type { PredictionRequestError } from '../src/services/predictionApi.ts';
import type { PatientDataPayload } from '../src/types/assessment.ts';

const SAMPLE_PAYLOAD: PatientDataPayload = {
  age: 52,
  gender: 'Male',
  total_bilirubin: 3.4,
  direct_bilirubin: 1.6,
  alkaline_phosphotase: 280,
  sgpt: 78,
  sgot: 92,
  total_proteins: 6.2,
  albumin: 2.9,
  ag_ratio: 0.88,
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

test('checkBackendHealth reports not-configured when base URL is empty', async () => {
  const status = await checkBackendHealth(undefined, '');
  assert.equal(status.state, 'not-configured');
  assert.equal(status.modelLoaded, false);
});

test('checkBackendHealth handles healthy model_loaded=true response', async () => {
  await withMockFetch(
    async () =>
      new Response(
        JSON.stringify({
          status: 'Healthy',
          application: 'Jaundice AI',
          model_loaded: true,
        }),
        { status: 200, headers: { 'Content-Type': 'application/json' } }
      ),
    async () => {
      const status = await checkBackendHealth(undefined, 'https://api.example.com/');
      assert.equal(status.state, 'healthy');
      assert.equal(status.modelLoaded, true);
    }
  );
});

test('checkBackendHealth handles model_loaded=false as model-unavailable', async () => {
  await withMockFetch(
    async () =>
      new Response(
        JSON.stringify({
          status: 'Degraded',
          application: 'Jaundice AI',
          model_loaded: false,
        }),
        { status: 200, headers: { 'Content-Type': 'application/json' } }
      ),
    async () => {
      const status = await checkBackendHealth(undefined, 'https://api.example.com');
      assert.equal(status.state, 'model-unavailable');
      assert.equal(status.modelLoaded, false);
    }
  );
});

test('checkBackendHealth reports unreachable when fetch throws', async () => {
  await withMockFetch(
    async () => {
      throw new TypeError('Failed to fetch');
    },
    async () => {
      const status = await checkBackendHealth(undefined, 'https://api.example.com');
      assert.equal(status.state, 'unreachable');
      assert.equal(status.modelLoaded, false);
    }
  );
});

test('submitAssessmentPrediction succeeds on valid Selector 1 response', async () => {
  let capturedUrl = '';
  let capturedMethod = '';

  await withMockFetch(
    async (input, init) => {
      capturedUrl = String(input);
      capturedMethod = init?.method ?? '';
      return new Response(
        JSON.stringify({
          project: 'Jaundice AI',
          prediction: 1,
          result: 'Liver Disease Class (Selector 1)',
          message: 'Experimental ILPD liver-disease classification. This is not a medical diagnosis.',
        }),
        { status: 200, headers: { 'Content-Type': 'application/json' } }
      );
    },
    async () => {
      const res = await submitAssessmentPrediction(
        SAMPLE_PAYLOAD,
        undefined,
        'https://api.example.com/'
      );
      assert.equal(capturedUrl, 'https://api.example.com/predict');
      assert.equal(capturedMethod, 'POST');
      assert.equal(res.prediction, 1);
      assert.equal(res.result, 'Liver Disease Class (Selector 1)');
    }
  );
});

test('submitAssessmentPrediction parses FastAPI 422 validation errors cleanly', async () => {
  await withMockFetch(
    async () =>
      new Response(
        JSON.stringify({
          detail: [{ loc: ['body', 'age'], msg: 'Input should be greater than 0' }],
        }),
        { status: 422, headers: { 'Content-Type': 'application/json' } }
      ),
    async () => {
      await assert.rejects(
        () => submitAssessmentPrediction(SAMPLE_PAYLOAD, undefined, 'https://api.example.com'),
        (err: PredictionRequestError) => {
          assert.equal(err.kind, 'validation');
          assert.equal(err.statusCode, 422);
          assert.equal(err.retryable, false);
          assert.match(err.message, /age: Input should be greater than 0/);
          return true;
        }
      );
    }
  );
});

test('submitAssessmentPrediction maps HTTP 503 to unavailable and retryable', async () => {
  await withMockFetch(
    async () =>
      new Response(JSON.stringify({ detail: 'ML model is not available.' }), {
        status: 503,
        headers: { 'Content-Type': 'application/json' },
      }),
    async () => {
      await assert.rejects(
        () => submitAssessmentPrediction(SAMPLE_PAYLOAD, undefined, 'https://api.example.com'),
        (err: PredictionRequestError) => {
          assert.equal(err.kind, 'unavailable');
          assert.equal(err.statusCode, 503);
          assert.equal(err.retryable, true);
          return true;
        }
      );
    }
  );
});

test('submitAssessmentPrediction maps HTTP 500 safely without leaking server detail', async () => {
  await withMockFetch(
    async () =>
      new Response(JSON.stringify({ detail: 'Traceback /srv/secret/app.py line 99' }), {
        status: 500,
        headers: { 'Content-Type': 'application/json' },
      }),
    async () => {
      await assert.rejects(
        () => submitAssessmentPrediction(SAMPLE_PAYLOAD, undefined, 'https://api.example.com'),
        (err: PredictionRequestError) => {
          assert.equal(err.kind, 'server');
          assert.equal(err.statusCode, 500);
          assert.equal(err.retryable, true);
          assert.ok(!err.message.includes('/srv/secret'));
          return true;
        }
      );
    }
  );
});

test('submitAssessmentPrediction rejects malformed JSON response shape', async () => {
  await withMockFetch(
    async () =>
      new Response(JSON.stringify({ prediction: 99 }), {
        status: 200,
        headers: { 'Content-Type': 'application/json' },
      }),
    async () => {
      await assert.rejects(
        () => submitAssessmentPrediction(SAMPLE_PAYLOAD, undefined, 'https://api.example.com'),
        (err: PredictionRequestError) => {
          assert.equal(err.kind, 'server');
          assert.equal(err.retryable, false);
          return true;
        }
      );
    }
  );
});

test('submitAssessmentPrediction maps fetch failure to retryable network error', async () => {
  await withMockFetch(
    async () => {
      throw new TypeError('NetworkError');
    },
    async () => {
      await assert.rejects(
        () => submitAssessmentPrediction(SAMPLE_PAYLOAD, undefined, 'https://api.example.com'),
        (err: PredictionRequestError) => {
          assert.equal(err.kind, 'network');
          assert.equal(err.retryable, true);
          return true;
        }
      );
    }
  );
});
