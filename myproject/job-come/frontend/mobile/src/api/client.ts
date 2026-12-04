import { clearCookies, readCookieHeader, updateCookiesFromResponse } from '../auth/cookieStore';
import { t } from '../i18n/translate';

const API_BASE = process.env.EXPO_PUBLIC_API_BASE_URL?.replace(/\/$/, '');

/** Notified when the server rejects the stored session, so the app can drop its cached view. */
let unauthorizedHandler: (() => void) | null = null;
export function onUnauthorized(handler: () => void): () => void {
  unauthorizedHandler = handler;
  return () => { if (unauthorizedHandler === handler) unauthorizedHandler = null; };
}

export class ApiError extends Error {
  constructor(message: string, public readonly status: number, public readonly code?: string) {
    super(message);
    this.name = 'ApiError';
  }
}

export async function apiRequest<T>(path: string, init: RequestInit = {}): Promise<T> {
  if (!API_BASE) throw new Error(t('errors.apiBase'));
  const headers = new Headers(init.headers);
  const cookie = await readCookieHeader();
  if (cookie) headers.set('Cookie', cookie);
  if (typeof init.body === 'string' && !headers.has('Content-Type')) headers.set('Content-Type', 'application/json');

  let response: Response;
  try {
    response = await fetch(`${API_BASE}${path}`, { ...init, headers });
  } catch {
    throw new Error(t('errors.network'));
  }
  await updateCookiesFromResponse(response.headers);
  if (response.status === 401) {
    await clearCookies();
    unauthorizedHandler?.();
  }
  if (!response.ok) {
    let message = t('errors.requestFailed', { status: response.status });
    let code: string | undefined;
    try {
      const body = await response.json() as { message?: string; detail?: string; code?: string };
      message = body.message ?? body.detail ?? message;
      code = body.code;
    } catch { /* Keep status-based copy for non-JSON errors. */ }
    throw new ApiError(message, response.status, code);
  }
  if (response.status === 204) return undefined as T;
  return await response.json() as T;
}

/**
 * Same call, same cookies, but the body is read as text. The server-rendered resume HTML
 * (a version preview) is shown through a WebView whose source is that string: the WebView's
 * own network stack would not carry the session cookie, so the fetch stays here.
 */
export async function apiRequestText(path: string, init: RequestInit = {}): Promise<string> {
  if (!API_BASE) throw new Error(t('errors.apiBase'));
  const headers = new Headers(init.headers);
  const cookie = await readCookieHeader();
  if (cookie) headers.set('Cookie', cookie);

  let response: Response;
  try {
    response = await fetch(`${API_BASE}${path}`, { ...init, headers });
  } catch {
    throw new Error(t('errors.network'));
  }
  await updateCookiesFromResponse(response.headers);
  if (response.status === 401) {
    await clearCookies();
    unauthorizedHandler?.();
  }
  if (!response.ok) {
    throw new ApiError(t('errors.requestFailed', { status: response.status }), response.status);
  }
  return await response.text();
}
