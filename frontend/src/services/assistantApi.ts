import type {
  AdminOverviewResponse,
  AssistantChatResponse,
  AssistantStatusResponse,
} from '../types/research';
import { requestJson } from './api.ts';

export async function fetchAssistantStatus(
  signal?: AbortSignal,
  baseUrlOverride?: string
): Promise<AssistantStatusResponse> {
  return requestJson<AssistantStatusResponse>('/api/v1/assistant/status', {
    signal,
    baseUrlOverride,
  });
}

export async function sendAssistantMessage(
  payload: {
    message: string;
    include_session_context?: boolean;
    session_summary?: string | null;
  },
  baseUrlOverride?: string
): Promise<AssistantChatResponse> {
  return requestJson<AssistantChatResponse>('/api/v1/assistant/chat', {
    method: 'POST',
    body: payload,
    baseUrlOverride,
  });
}

export async function fetchAdminOverview(
  token: string,
  signal?: AbortSignal,
  baseUrlOverride?: string
): Promise<AdminOverviewResponse> {
  return requestJson<AdminOverviewResponse>('/api/v1/admin/overview', {
    token,
    signal,
    baseUrlOverride,
  });
}
