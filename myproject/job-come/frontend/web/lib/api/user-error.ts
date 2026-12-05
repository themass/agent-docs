import {
  ApiError,
  USER_NETWORK_ERROR,
  USER_SERVICE_UNAVAILABLE,
  USER_UNREACHABLE,
} from "@/lib/api/errors";
import {
  codeMessage,
  errorCopy,
  normalizeLocale,
  statusMessage,
} from "@/lib/api/error-messages";
import { isChineseLocale } from "@/lib/locale";

export {
  USER_NETWORK_ERROR,
  USER_SERVICE_UNAVAILABLE,
  USER_UNREACHABLE,
} from "@/lib/api/errors";

export const USER_NETWORK_ERROR_EN = errorCopy("en").network;
export const USER_SERVICE_UNAVAILABLE_EN = errorCopy("en").serviceUnavailable;
export const USER_UNREACHABLE_EN = errorCopy("en").unreachable;

const TECHNICAL_MARKERS: RegExp[] = [
  /https?:\/\//i,
  /127\.0\.0\.1/i,
  /localhost/i,
  /\/health\b/i,
  /\/api\/v1/i,
  /ECONNREFUSED/i,
  /ECONNRESET/i,
  /ENOTFOUND/i,
  /ETIMEDOUT/i,
  /failed to proxy/i,
  /fetch failed/i,
  /load failed/i,
  /network error/i,
  /socket hang up/i,
  /unexpected token/i,
  /syntaxerror/i,
  /internal server error/i,
  /^HTTP \d{3}$/i,
  /litellm/i,
  /openai/i,
  /traceback/i,
  /sqlalchemy/i,
  /pydantic/i,
];

/**
 * Codes whose server message is more useful than any fixed copy we could write here.
 *
 * `invalid_upload` covers every reason a file or a pasted block cannot become a
 * profile — wrong extension, too large, too short to extract anything — and the
 * difference between them is the whole of what the user needs to hear. The entry in
 * `CODE_MESSAGES` stays as the floor for when the message is unusable.
 */
const CODE_PREFERS_SERVER_MESSAGE = new Set<string>(["invalid_upload"]);

/**
 * Latin-script prose with no technical markers. `looksTechnical` exists to catch stack
 * traces and URLs; an English sentence is neither, but it is still not copy we would
 * show a Chinese-speaking user. Anything essentially free of CJK is treated as internal.
 */
function looksForeign(message: string): boolean {
  const letters = message.replace(/[^\p{L}]/gu, "");
  if (letters.length === 0) return false;
  const cjk = letters.match(/[一-鿿]/g)?.length ?? 0;
  return cjk / letters.length < 0.2;
}

function looksTechnical(message: string): boolean {
  const text = message.trim();
  if (!text) return true;
  if (text.length > 180) return true;
  return TECHNICAL_MARKERS.some((re) => re.test(text));
}

function statusFallback(status: number, fallback: string, locale = "zh-CN"): string {
  const message = statusMessage(locale, status);
  if (message) return message;
  if (status >= 500) return errorCopy(locale).serviceUnavailable;
  return fallback;
}

/** Map API / network failures to copy safe for end users (no URLs, health, stack traces). */
export function userFacingApiError(
  error: unknown,
  fallback?: string,
  locale = "zh-CN",
): string {
  const copy = errorCopy(locale);
  const isZh = isChineseLocale(locale);
  const resolvedFallback = fallback ?? copy.generic;

  if (error instanceof ApiError) {
    const detail = error.serverMessage?.trim();
    if (
      isZh &&
      error.code &&
      CODE_PREFERS_SERVER_MESSAGE.has(error.code) &&
      detail &&
      !looksTechnical(detail) &&
      !looksForeign(detail)
    ) {
      return detail;
    }
    const mapped = error.code ? codeMessage(locale, error.code) : undefined;
    if (mapped) return mapped;
    // Only text from the wire gets sanitized. With no server message the request never
    // reached our API, so the caller's domain fallback ("登录失败") would be a guess
    // about a request that was not refused — and `ApiError` has already picked copy that
    // says so.
    if (!detail) {
      if (!isZh) {
        if (error.message === USER_SERVICE_UNAVAILABLE) return copy.serviceUnavailable;
        if (error.message === USER_UNREACHABLE) return copy.unreachable;
      }
      return error.message;
    }
    if (isZh && !looksTechnical(detail) && !looksForeign(detail)) {
      return detail;
    }
    return statusFallback(error.status, resolvedFallback, locale);
  }

  if (error instanceof Error) {
    const msg = error.message.trim();
    if (!msg || looksTechnical(msg) || (!isZh && looksForeign(msg))) {
      if (/failed to fetch|load failed|network/i.test(msg)) {
        return copy.network;
      }
      return resolvedFallback;
    }
    if (!isZh && !looksForeign(msg)) {
      return resolvedFallback;
    }
    return msg;
  }

  return resolvedFallback;
}

/** Resume export domain hints on top of generic sanitizer. */
export function userFacingExportError(error: unknown, locale = "zh-CN"): string {
  const copy = errorCopy(locale);
  const raw = error instanceof Error ? error.message : "";
  if (/no resume draft|no bilingual draft/i.test(raw)) {
    return copy.noDraft;
  }
  return userFacingApiError(error, copy.exportFailed, locale);
}

/**
 * Sanitizer for an agent **error** string — a failure message, never a reply.
 */
export function userFacingAgentMessage(text: string, locale = "zh-CN"): string {
  const copy = errorCopy(locale);
  const isZh = isChineseLocale(locale);
  const trimmed = text.trim();
  if (!trimmed) return trimmed;
  if (isZh && !looksTechnical(trimmed) && !looksForeign(trimmed)) {
    return trimmed;
  }
  if (
    /unavailable|provider|configured llm|multiple retries|rate limit|timeout/i.test(trimmed)
  ) {
    return copy.agentBusy;
  }
  return copy.agentFailed;
}

const ASSISTANT_LEAK_MARKERS: RegExp[] = [
  /https?:\/\//i,
  /127\.0\.0\.1/i,
  /localhost/i,
  /\/api\/v1/i,
  /ECONNREFUSED|ECONNRESET|ENOTFOUND|ETIMEDOUT/i,
  /traceback \(most recent call last\)/i,
  /litellm/i,
  /sqlalchemy/i,
];

export function userFacingAssistantText(text: string, locale = "zh-CN"): string {
  const trimmed = text.trim();
  if (!trimmed) return trimmed;
  if (ASSISTANT_LEAK_MARKERS.some((re) => re.test(trimmed))) {
    return errorCopy(locale).agentFailed;
  }
  return trimmed;
}

/** Elevate / bilingual preview. */
export function userFacingElevateError(error: unknown, locale = "zh-CN"): string {
  const copy = errorCopy(locale);
  if (error instanceof DOMException && error.name === "AbortError") {
    return copy.elevateTimeout;
  }
  const raw = error instanceof Error ? error.message : "";
  if (/ECONNRESET|hang up|Failed to proxy|timeout|aborted/i.test(raw)) {
    return copy.elevateInterrupted;
  }
  return userFacingApiError(error, copy.elevateFailed, locale);
}
