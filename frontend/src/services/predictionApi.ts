import type { PatientDataPayload, PredictionApiResponse } from '../types/assessment';

export interface PredictionRequestError {
  kind:
    | 'not-configured'
    | 'network'
    | 'timeout'
    | 'validation'
    | 'unavailable'
    | 'server';
  statusCode?: number;
  message: string;
  retryable: boolean;
}

export interface BackendHealthStatus {
  state:
    | 'idle'
    | 'not-configured'
    | 'healthy'
    | 'model-unavailable'
    | 'unreachable'
    | 'error';
  modelLoaded: boolean;
  message: string;
  statusCode?: number;
}

const RAW_API_BASE_URL =
  (import.meta.env?.VITE_API_BASE_URL as string | undefined)?.trim() ?? '';

function getNormalizedBaseUrl(baseUrlOverride?: string): string {
  const source =
    baseUrlOverride !== undefined ? baseUrlOverride.trim() : RAW_API_BASE_URL;
  return source.replace(/\/+$/, '');
}

export function isApiConfigured(baseUrlOverride?: string): boolean {
  return getNormalizedBaseUrl(baseUrlOverride).length > 0;
}

export function getApiBaseUrlLabel(baseUrlOverride?: string): string {
  return isApiConfigured(baseUrlOverride)
    ? getNormalizedBaseUrl(baseUrlOverride)
    : 'VITE_API_BASE_URL not set';
}

function createTimeoutController(
  timeoutMs: number,
  externalSignal?: AbortSignal
): { signal: AbortSignal; cleanup: () => void; didTimeout: () => boolean } {
  const controller = new AbortController();
  let timedOut = false;

  const timer = globalThis.setTimeout(() => {
    timedOut = true;
    controller.abort();
  }, timeoutMs);

  const onExternalAbort = () => controller.abort();
  if (externalSignal) {
    if (externalSignal.aborted) {
      controller.abort();
    } else {
      externalSignal.addEventListener('abort', onExternalAbort, { once: true });
    }
  }

  return {
    signal: controller.signal,
    didTimeout: () => timedOut,
    cleanup: () => {
      globalThis.clearTimeout(timer);
      externalSignal?.removeEventListener('abort', onExternalAbort);
    },
  };
}

function formatValidationDetail(body: unknown): string | null {
  if (!body || typeof body !== 'object' || !('detail' in body)) {
    return null;
  }

  const detail = (body as { detail: unknown }).detail;

  if (typeof detail === 'string' && detail.trim().length > 0) {
    // Guard against accidentally long or path-like messages
    if (detail.includes('\\') || detail.includes('/app/') || detail.length > 200) {
      return null;
    }
    return detail;
  }

  if (Array.isArray(detail) && detail.length > 0) {
    const items = detail
      .slice(0, 3)
      .map((entry) => {
        if (!entry || typeof entry !== 'object') return null;
        const loc = (entry as { loc?: unknown }).loc;
        const msg = (entry as { msg?: unknown }).msg;
        const field = Array.isArray(loc) ? String(loc[loc.length - 1] ?? '') : '';
        if (typeof msg === 'string' && msg.length > 0) {
          return field ? `${field}: ${msg}` : msg;
        }
        return null;
      })
      .filter((v): v is string => v !== null);

    if (items.length > 0) {
      return `Validation error (${items.join('; ')})`;
    }
  }

  return null;
}

function isValidPredictionPayload(data: unknown): data is PredictionApiResponse {
  if (!data || typeof data !== 'object') return false;
  const candidate = data as Partial<PredictionApiResponse>;
  return (
    (candidate.prediction === 1 || candidate.prediction === 2) &&
    typeof candidate.result === 'string' &&
    candidate.result.length > 0 &&
    typeof candidate.message === 'string' &&
    typeof candidate.project === 'string'
  );
}

/**
 * Checks FastAPI GET /health to verify backend reachability and ML model readiness.
 */
export async function checkBackendHealth(
  externalSignal?: AbortSignal,
  baseUrlOverride?: string
): Promise<BackendHealthStatus> {
  if (!isApiConfigured(baseUrlOverride)) {
    return {
      state: 'not-configured',
      modelLoaded: false,
      message: 'Set VITE_API_BASE_URL (for example in frontend/.env) to connect to FastAPI.',
    };
  }

  const endpoint = `${getNormalizedBaseUrl(baseUrlOverride)}/health`;
  const { signal, cleanup, didTimeout } = createTimeoutController(45000, externalSignal);

  try {
    const response = await fetch(endpoint, {
      method: 'GET',
      headers: { Accept: 'application/json' },
      signal,
    });

    if (!response.ok) {
      return {
        state: 'error',
        modelLoaded: false,
        statusCode: response.status,
        message: `Health endpoint returned HTTP ${response.status}.`,
      };
    }

    const data = (await response.json()) as {
      status?: unknown;
      model_loaded?: unknown;
    };

    const modelLoaded = data?.model_loaded === true;

    if (!modelLoaded) {
      return {
        state: 'model-unavailable',
        modelLoaded: false,
        statusCode: response.status,
        message: 'Backend is reachable, but the ML model is not loaded on the server.',
      };
    }

    return {
      state: 'healthy',
      modelLoaded: true,
      statusCode: response.status,
      message: 'Backend service is healthy and the ML pipeline is loaded.',
    };
  } catch (err) {
    if (err instanceof DOMException && err.name === 'AbortError' && !didTimeout()) {
      throw err;
    }
    return {
      state: 'unreachable',
      modelLoaded: false,
      message: didTimeout()
        ? 'Health check timed out. The backend server may be starting up or offline.'
        : 'Cannot reach the FastAPI backend. Check that the server is running and CORS allows this origin.',
    };
  } finally {
    cleanup();
  }
}

/**
 * Submits validated 10-feature ILPD payload to FastAPI POST /predict.
 * Handles 400, 422, 500, 503, network failures, timeouts, and invalid JSON safely.
 */
export async function submitAssessmentPrediction(
  payload: PatientDataPayload,
  externalSignal?: AbortSignal,
  baseUrlOverride?: string
): Promise<PredictionApiResponse> {
  if (!isApiConfigured(baseUrlOverride)) {
    const error: PredictionRequestError = {
      kind: 'not-configured',
      retryable: false,
      message:
        'VITE_API_BASE_URL is not configured. Copy frontend/.env.example to frontend/.env and set the FastAPI backend URL.',
    };
    throw error;
  }

  const endpoint = `${getNormalizedBaseUrl(baseUrlOverride)}/predict`;
  const { signal, cleanup, didTimeout } = createTimeoutController(50000, externalSignal);

  let response: Response;
  try {
    response = await fetch(endpoint, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        Accept: 'application/json',
      },
      body: JSON.stringify(payload),
      signal,
    });
  } catch (err) {
    cleanup();
    if (err instanceof DOMException && err.name === 'AbortError') {
      if (didTimeout()) {
        const timeoutError: PredictionRequestError = {
          kind: 'timeout',
          retryable: true,
          message:
            'The prediction request timed out. The backend server may be waking up or temporarily unavailable.',
        };
        throw timeoutError;
      }
      throw err;
    }
    const networkError: PredictionRequestError = {
      kind: 'network',
      retryable: true,
      message:
        'Unable to reach the FastAPI backend (network or CORS error). Please check the server status and try again.',
    };
    throw networkError;
  }

  cleanup();

  if (!response.ok) {
    let parsedBody: unknown = null;
    try {
      parsedBody = await response.json();
    } catch {
      parsedBody = null;
    }

    if (response.status === 503) {
      const unavailableError: PredictionRequestError = {
        kind: 'unavailable',
        statusCode: 503,
        retryable: true,
        message: 'The ML model is currently unavailable on the server (HTTP 503).',
      };
      throw unavailableError;
    }

    if (response.status === 400 || response.status === 422) {
      const safeDetail = formatValidationDetail(parsedBody);
      const validationError: PredictionRequestError = {
        kind: 'validation',
        statusCode: response.status,
        retryable: false,
        message:
          safeDetail ??
          `The server rejected the submitted laboratory values (HTTP ${response.status}).`,
      };
      throw validationError;
    }

    const serverError: PredictionRequestError = {
      kind: 'server',
      statusCode: response.status,
      retryable: true,
      message: `Prediction service encountered a server error (HTTP ${response.status}). Please try again later.`,
    };
    throw serverError;
  }

  let data: unknown;
  try {
    data = await response.json();
  } catch {
    const parseError: PredictionRequestError = {
      kind: 'server',
      statusCode: response.status,
      retryable: true,
      message: 'Received an unreadable response from the prediction API.',
    };
    throw parseError;
  }

  if (!isValidPredictionPayload(data)) {
    const shapeError: PredictionRequestError = {
      kind: 'server',
      statusCode: response.status,
      retryable: false,
      message: 'API response did not match the expected prediction-only schema.',
    };
    throw shapeError;
  }

  return data;
}
