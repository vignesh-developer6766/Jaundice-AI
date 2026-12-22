import type { AuthTokenResponse, AuthUser } from '../types/research';
import { requestJson } from './api.ts';

export async function registerUser(
  payload: {
    email: string;
    full_name: string;
    password: string;
    requested_role?: 'researcher' | 'clinician';
  },
  baseUrlOverride?: string
): Promise<AuthTokenResponse> {
  return requestJson<AuthTokenResponse>('/api/v1/auth/register', {
    method: 'POST',
    body: payload,
    baseUrlOverride,
  });
}

export async function loginUser(
  payload: { email: string; password: string },
  baseUrlOverride?: string
): Promise<AuthTokenResponse> {
  return requestJson<AuthTokenResponse>('/api/v1/auth/login', {
    method: 'POST',
    body: payload,
    baseUrlOverride,
  });
}

export async function fetchCurrentUser(
  token: string,
  baseUrlOverride?: string
): Promise<AuthUser> {
  return requestJson<AuthUser>('/api/v1/auth/me', {
    token,
    baseUrlOverride,
  });
}
