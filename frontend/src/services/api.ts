export interface ApiClientError {
  kind:
    | 'not-configured'
    | 'network'
    | 'timeout'
    | 'validation'
    | 'unauthorized'
    | 'forbidden'
    | 'not-found'
    | 'conflict'
    | 'rate-limit'
    | 'unavailable'
    | 'server';
  statusCode?: number;
  message: string;
  retryable: boolean;
}

const RAW_API_BASE_URL =
  (import.meta.env?.VITE_API_BASE_URL as string | undefined)?.trim() ?? '';

export function getNormalizedBaseUrl(baseUrlOverride?: string): string {
  const source =
    baseUrlOverride !== undefined ? baseUrlOverride.trim() : RAW_API_BASE_URL;
  return source.replace(/\/+$/, '');
}

export function isApiBaseConfigured(baseUrlOverride?: string): boolean {
  return getNormalizedBaseUrl(baseUrlOverride).length > 0;
}

function extractSafeDetail(body: unknown): string | null {
  if (!body || typeof body !== 'object' || !('detail' in body)) {
    return null;
  }

  const detail = (body as { detail: unknown }).detail;
  if (typeof detail === 'string' && detail.trim().length > 0) {
    if (detail.includes('\\') || detail.includes('/app/') || detail.length > 220) {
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
        return typeof msg === 'string' && msg.length > 0
          ? field
            ? `${field}: ${msg}`
            : msg
          : null;
      })
      .filter((item): item is string => item !== null);
    if (items.length > 0) {
      return `Validation error (${items.join('; ')})`;
    }
  }

  return null;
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

  const onAbort = () => controller.abort();
  if (externalSignal) {
    if (externalSignal.aborted) {
      controller.abort();
    } else {
      externalSignal.addEventListener('abort', onAbort, { once: true });
    }
  }

  return {
    signal: controller.signal,
    didTimeout: () => timedOut,
    cleanup: () => {
      globalThis.clearTimeout(timer);
      externalSignal?.removeEventListener('abort', onAbort);
    },
  };
}

export function buildQueryString(
  params: Record<string, string | number | boolean | undefined | null>
): string {
  const searchParams = new URLSearchParams();
  for (const [key, value] of Object.entries(params)) {
    if (value !== undefined && value !== null && String(value).trim() !== '') {
      searchParams.set(key, String(value));
    }
  }
  const encoded = searchParams.toString();
  return encoded ? `?${encoded}` : '';
}

export interface RequestJsonOptions {
  method?: 'GET' | 'POST';
  body?: unknown;
  token?: string | null;
  signal?: AbortSignal;
  baseUrlOverride?: string;
  timeoutMs?: number;
}

export async function requestJson<T>(
  path: string,
  options: RequestJsonOptions = {}
): Promise<T> {
  const {
    method = 'GET',
    body,
    token,
    signal: externalSignal,
    baseUrlOverride,
    timeoutMs = 30000,
  } = options;

  if (!isApiBaseConfigured(baseUrlOverride)) {
    throw {
      kind: 'not-configured',
      message: 'VITE_API_BASE_URL is not configured.',
      retryable: false,
    } satisfies ApiClientError;
  }

  const url = `${getNormalizedBaseUrl(baseUrlOverride)}${path}`;
  const { signal, cleanup, didTimeout } = createTimeoutController(
    timeoutMs,
    externalSignal
  );

  try {
    const response = await fetch(url, {
      method,
      headers: {
        Accept: 'application/json',
        ...(body !== undefined ? { 'Content-Type': 'application/json' } : {}),
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
      },
      body: body !== undefined ? JSON.stringify(body) : undefined,
      signal,
    });

    let parsed: unknown = null;
    try {
      parsed = await response.json();
    } catch {
      parsed = null;
    }

    if (!response.ok) {
      const safeDetail = extractSafeDetail(parsed);
      if (response.status === 401) {
        throw {
          kind: 'unauthorized',
          statusCode: 401,
          message: safeDetail ?? 'Authentication required or session expired.',
          retryable: false,
        } satisfies ApiClientError;
      }
      if (response.status === 403) {
        throw {
          kind: 'forbidden',
          statusCode: 403,
          message: safeDetail ?? 'Insufficient permissions for this resource.',
          retryable: false,
        } satisfies ApiClientError;
      }
      if (response.status === 409) {
        throw {
          kind: 'conflict',
          statusCode: 409,
          message: safeDetail ?? 'A conflicting record already exists.',
          retryable: false,
        } satisfies ApiClientError;
      }
      if (response.status === 429) {
        throw {
          kind: 'rate-limit',
          statusCode: 429,
          message: safeDetail ?? 'Too many requests. Please wait before trying again.',
          retryable: true,
        } satisfies ApiClientError;
      }
      if (response.status === 400 || response.status === 422) {
        throw {
          kind: 'validation',
          statusCode: response.status,
          message: safeDetail ?? 'Submitted request values did not pass backend validation.',
          retryable: false,
        } satisfies ApiClientError;
      }
      if (response.status === 404) {
        throw {
          kind: 'not-found',
          statusCode: 404,
          message: safeDetail ?? 'Requested resource or country code was not found.',
          retryable: false,
        } satisfies ApiClientError;
      }
      if (response.status === 503) {
        throw {
          kind: 'unavailable',
          statusCode: 503,
          message:
            safeDetail ??
            'Requested ML or public-health analytics resource is temporarily unavailable.',
          retryable: true,
        } satisfies ApiClientError;
      }
      throw {
        kind: 'server',
        statusCode: response.status,
        message: 'Backend returned an internal server error. Please try again shortly.',
        retryable: true,
      } satisfies ApiClientError;
    }

    if (parsed === null || typeof parsed !== 'object') {
      throw {
        kind: 'server',
        statusCode: response.status,
        message: 'Received an unexpected empty or non-JSON response from FastAPI.',
        retryable: true,
      } satisfies ApiClientError;
    }

    return parsed as T;
  } catch (err) {
    if (err instanceof DOMException && err.name === 'AbortError') {
      if (didTimeout()) {
        throw {
          kind: 'timeout',
          message: 'Request timed out waiting for the FastAPI backend.',
          retryable: true,
        } satisfies ApiClientError;
      }
      throw err;
    }

    if (typeof err === 'object' && err !== null && 'kind' in err && 'message' in err) {
      throw err;
    }

    throw {
      kind: 'network',
      message: 'Unable to reach the FastAPI service. Verify backend availability and CORS.',
      retryable: true,
    } satisfies ApiClientError;
  } finally {
    cleanup();
  }
}
