import { fetch as expoFetch } from 'expo/fetch';
import { readCookieHeader, updateCookiesFromResponse } from '../auth/cookieStore';
import { t } from '../i18n/translate';

const API_BASE = process.env.EXPO_PUBLIC_API_BASE_URL?.replace(/\/$/, '');

export type AgentSession = {
  id: string;
  deerflow_thread_id: string;
  role_id: string | null;
  status: string;
  profile_id: string | null;
  created_at: string;
};

export type AgentMessageRecord = {
  id: string;
  session_id: string;
  role: string;
  event_type: string;
  content: string | null;
  payload: Record<string, unknown> | null;
  created_at: string;
  client_message_id?: string | null;
};

/** Mirrors the web event union (lib/types/agent.ts); unknown types are ignored, not fatal. */
export type AgentStreamEvent =
  | { type: 'token'; content?: string }
  | { type: 'skill'; name?: string }
  | { type: 'thinking'; content?: string }
  | { type: 'tool_start'; name?: string; args?: unknown }
  | { type: 'tool_result'; name?: string; result?: string }
  | { type: 'plan_todos'; todos?: Record<string, unknown>[] }
  | { type: 'subagent_start'; name?: string; description?: string }
  | { type: 'subagent_done'; name?: string; result?: string }
  | { type: 'usage'; total_tokens?: number }
  | { type: 'error'; message?: string }
  | { type: 'queued'; waited_sec?: number; ahead?: number }
  | { type: 'done' }
  | { type: 'ping' }
  | { type: 'confirm'; confirm_id?: string; profile_id?: string; patch?: Record<string, unknown>; preview?: Record<string, unknown> };

/** Where the user is standing when they send the message, so the agent knows what "this one"
 * refers to. Mirrors AgentUiContext on the server (schemas/agent.py). */
export type AgentUiFocus = { path: string; kind?: string; label?: string; excerpt?: string | null };
export type AgentUiContext = {
  page: string;
  step: string;
  focus?: AgentUiFocus | null;
  mock_session_id?: string | null;
  intent?: 'archive' | null;
};

export function createAgentSession(body: {
  profile_id?: string | null;
  job_id?: string | null;
  role_id?: string;
}): Promise<AgentSession> {
  return apiJson<AgentSession>('/agent/sessions', { method: 'POST', body: JSON.stringify(body) });
}

export function listAgentMessages(sessionId: string): Promise<{ session_id: string; messages: AgentMessageRecord[] }> {
  return apiJson(`/agent/sessions/${encodeURIComponent(sessionId)}/messages`);
}

/** The agent proposes a profile change; the user accepts or refuses exactly that proposal. */
export function confirmAgentPatch(sessionId: string, confirmId: string, approved: boolean): Promise<unknown> {
  return apiJson(`/agent/sessions/${encodeURIComponent(sessionId)}/confirm`, {
    method: 'POST',
    body: JSON.stringify({ confirm_id: confirmId, approved }),
  });
}

export function cancelAgentRun(sessionId: string): Promise<{ cancelled: boolean }> {
  return apiJson(`/agent/sessions/${encodeURIComponent(sessionId)}/cancel`, { method: 'POST' });
}

async function apiJson<T>(path: string, init: RequestInit = {}): Promise<T> {
  if (!API_BASE) throw new Error(t('errors.apiBaseShort'));
  const headers = new Headers(init.headers);
  const cookie = await readCookieHeader();
  if (cookie) headers.set('Cookie', cookie);
  if (typeof init.body === 'string' && !headers.has('Content-Type')) headers.set('Content-Type', 'application/json');
  const response = await fetch(`${API_BASE}${path}`, { ...init, headers });
  await updateCookiesFromResponse(response.headers);
  if (!response.ok) {
    let message = t('errors.requestFailed', { status: response.status });
    try {
      const body = await response.json() as { message?: string; detail?: string };
      message = body.message ?? body.detail ?? message;
    } catch { /* keep status copy */ }
    throw new Error(message);
  }
  return await response.json() as T;
}

/**
 * SSE over POST. The global RN fetch is an XHR shim whose body never streams, so this uses
 * expo/fetch (OkHttp under the hood), which yields chunks as they arrive. Same event protocol
 * as the web client: `data: {json}` separated by blank lines.
 */
export async function streamAgentMessage(
  sessionId: string,
  body: { content: string; client_message_id?: string | null; ui_context?: AgentUiContext | null },
  onEvent: (event: AgentStreamEvent) => void,
  options?: { signal?: AbortSignal },
): Promise<void> {
  if (!API_BASE) throw new Error(t('errors.apiBaseShort'));
  const headers = new Headers({ 'Content-Type': 'application/json', Accept: 'text/event-stream' });
  const cookie = await readCookieHeader();
  if (cookie) headers.set('Cookie', cookie);

  const response = await expoFetch(`${API_BASE}/agent/sessions/${encodeURIComponent(sessionId)}/messages`, {
    method: 'POST',
    headers,
    body: JSON.stringify({
      content: body.content,
      attachments: [],
      reply_locale: 'zh-CN',
      ui_context: body.ui_context ?? null,
      client_message_id: body.client_message_id ?? null,
    }),
    signal: options?.signal,
  });
  await updateCookiesFromResponse(response.headers as unknown as Headers);

  if (!response.ok) {
    let message = t('errors.requestFailed', { status: response.status });
    try {
      const payload = await response.json() as { message?: string; detail?: string };
      message = payload.message ?? payload.detail ?? message;
    } catch { /* keep status copy */ }
    throw new Error(message);
  }
  const stream = response.body;
  if (!stream) throw new Error(t('errors.streamMissing'));

  const reader = stream.getReader();
  const decoder = new TextDecoder();
  let buffer = '';
  const consume = (chunk: string) => {
    for (const part of chunk.split('\n\n')) {
      const line = part.trim();
      if (!line.startsWith('data:')) continue;
      const json = line.slice(5).trim();
      if (!json) continue;
      try { onEvent(JSON.parse(json) as AgentStreamEvent); }
      catch { /* A malformed frame must not end a live interview. */ }
    }
  };

  while (true) {
    const { done, value } = await reader.read();
    if (value) { buffer += decoder.decode(value, { stream: true }); const parts = buffer.split('\n\n'); buffer = parts.pop() ?? ''; for (const p of parts) consume(p); }
    if (done) { buffer += decoder.decode(); if (buffer.trim()) consume(buffer); break; }
  }
}
