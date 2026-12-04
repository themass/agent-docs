import {
  ApiError,
  USER_NETWORK_ERROR,
  USER_SERVICE_UNAVAILABLE,
  USER_UNREACHABLE,
} from "@/lib/api/errors";
import { isChineseLocale } from "@/lib/locale";

export {
  USER_NETWORK_ERROR,
  USER_SERVICE_UNAVAILABLE,
  USER_UNREACHABLE,
} from "@/lib/api/errors";

export const USER_NETWORK_ERROR_EN =
  "Unable to connect to the server. Please check your network and try again.";
export const USER_SERVICE_UNAVAILABLE_EN =
  "Service is temporarily unavailable. Please try again later.";
export const USER_UNREACHABLE_EN =
  "Could not reach the service. Please try again shortly or refresh the page.";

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
 * Server `code` -> user-facing copy. This is the reliable layer: it does not depend on
 * the server's own wording, so an error message written in English for a log cannot
 * reach the user through it. `looksTechnical` does not catch those — plain English prose
 * carries none of its markers, which is how 「Invalid email or password」 ended up on the
 * login form.
 *
 * Service messages are user-facing Chinese now, so this map is a second line of defence
 * rather than the only one. Keep both: the copy here can be more specific about what to
 * do next than an exception message written at the point of failure.
 */
const CODE_MESSAGES: Record<string, string> = {
  // Account & session
  invalid_credentials: "邮箱或密码不正确，请重新输入。",
  email_taken: "这个邮箱已经注册过了，可以直接登录或用「忘记密码」找回。",
  invalid_password: "当前密码不正确。",
  session_invalid: "登录状态已失效，请重新登录。",
  login_required: "请先登录后再继续。",
  unauthorized: "请先登录。",
  guest_required: "请先创建访客会话。",
  guest_session_required: "请先创建访客会话。",
  // Email verification & password reset
  invalid_token: "链接无效或已过期，请重新发起。",
  invalid_verification_code: "验证码不正确，请检查邮件里的 4 位数字。",
  verification_expired: "验证码已过期，请重新发送验证邮件。",
  verification_locked: "验证码输错次数过多，请重新发送验证邮件。",
  email_not_configured: "邮件服务还没配置好，暂时发不出邮件，请联系我们。",
  // Profile
  invalid_upload: "这份内容暂时没法建档，请换一个文件或多写一些内容再试。",
  forbidden: "您没有权限执行此操作。",
  profile_not_found: "档案不存在或已删除。",
  version_conflict: "档案已被更新，请刷新后重试。",
  // Resume drafts & exports
  draft_not_found: "没找到这份优化稿，请先重新生成预览。",
  export_job_not_found: "没找到这次导出任务，请重新导出一次。",
  // Jobs, applications, interviews
  job_not_found: "职位不存在或已删除。",
  application_not_found: "投递记录不存在或已删除。",
  question_not_found: "题目不存在或已删除。",
  mock_session_not_found: "模拟面试不存在或已删除。",
  mock_session_closed: "这场模拟面试已经结束了。",
  unsafe_url: "这个链接地址不被支持，请改用公开网页地址。",
  fetch_failed: "没能读取这个链接，请改为直接粘贴 JD 原文。",
  // Agent
  agent_session_not_found: "会话不存在或已删除。",
  session_not_found: "会话不存在或已删除。",
  confirmation_not_found: "没找到这条待确认的改动，可能已经处理过了。",
  confirmation_stale: "简历已更新，为避免覆盖，请让舟卡基于最新简历重新生成修改确认。",
  confirmation_superseded: "这条修改已被更新的卡片取代，请确认对话里最新一张修改卡片。",
  confirmation_processed: "这条修改已经处理，请刷新会话查看结果。",
  confirmation_unrecoverable: "旧确认缺少版本信息，请让舟卡重新生成修改确认。",
  confirmation_rejected: "这条修改已被拒绝，请让舟卡重新生成修改确认。",
  confirmation_applied: "这条修改已保存；如需撤销，请使用简历版本历史。",
  confirmation_expired: "这条确认已过期，请重新发起。",
  job_save_failed: "职位没保存成功，请稍后重试。",
  attachment_too_large: "附件太大了，请压缩图片或分几条消息发送。",
  attachment_rejected: "这个附件暂时发不了，舟卡只支持图片和语音，文档请用上传简历入口。",
  invalid_request: "提交的信息有误，请检查后重试。",
  // Infrastructure
  database_unavailable: "服务暂时繁忙，请稍后重试。",
  validation_error: "提交的信息有误，请检查后重试。",
};

const CODE_MESSAGES_EN: Record<string, string> = {
  // Account & session
  invalid_credentials: "Incorrect email or password. Please try again.",
  email_taken: "This email is already registered. Please sign in or reset your password.",
  invalid_password: "Your current password is incorrect.",
  session_invalid: "Your session has expired. Please sign in again.",
  login_required: "Please sign in to continue.",
  unauthorized: "Please sign in.",
  guest_required: "Please start a guest session first.",
  guest_session_required: "Please start a guest session first.",
  // Email verification & password reset
  invalid_token: "This link is invalid or has expired. Please request a new one.",
  invalid_verification_code: "Incorrect verification code. Please check the 4-digit code in your email.",
  verification_expired: "Verification code expired. Please resend the verification email.",
  verification_locked: "Too many failed attempts. Please resend the verification email.",
  email_not_configured: "Email service is not configured yet. Please contact us.",
  // Profile
  invalid_upload: "Could not build a profile from this content. Please try another file or add more detail.",
  forbidden: "You do not have permission to perform this action.",
  profile_not_found: "Profile not found or has been deleted.",
  version_conflict: "Your profile was updated elsewhere. Please refresh and try again.",
  // Resume drafts & exports
  draft_not_found: "Draft not found. Please regenerate the preview first.",
  export_job_not_found: "Export job not found. Please try exporting again.",
  // Jobs, applications, interviews
  job_not_found: "Job not found or has been deleted.",
  application_not_found: "Application record not found or has been deleted.",
  question_not_found: "Question not found or has been deleted.",
  mock_session_not_found: "Mock interview session not found or has been deleted.",
  mock_session_closed: "This mock interview has already ended.",
  unsafe_url: "This URL is not supported. Please use a public web page URL.",
  fetch_failed: "Could not fetch that link. Please paste the JD text directly.",
  // Agent
  agent_session_not_found: "Conversation not found or has been deleted.",
  session_not_found: "Conversation not found or has been deleted.",
  confirmation_not_found: "Pending confirmation not found — it may have already been processed.",
  confirmation_stale: "Your resume changed since this suggestion was made. Ask JobCome to generate a fresh confirmation.",
  confirmation_superseded: "This suggestion was replaced by a newer card in the chat.",
  confirmation_processed: "This change has already been processed. Refresh the conversation to see the result.",
  confirmation_unrecoverable: "This older confirmation is missing version metadata. Ask JobCome to regenerate it.",
  confirmation_rejected: "This change was declined. Ask JobCome to generate a new suggestion if needed.",
  confirmation_applied: "This change has been saved. Use Resume Version History if you want to revert.",
  confirmation_expired: "This confirmation has expired. Please try again.",
  job_save_failed: "Could not save the job. Please try again later.",
  attachment_too_large: "Attachment is too large. Please compress the image or split it across messages.",
  attachment_rejected: "This attachment type isn't supported in chat (images and audio only; use Resume Upload for documents).",
  invalid_request: "Some submitted fields are invalid. Please check and try again.",
  // Infrastructure
  database_unavailable: "Service is temporarily busy. Please try again shortly.",
  validation_error: "Some submitted fields are invalid. Please check and try again.",
};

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
  if (!isChineseLocale(locale)) {
    if (status === 401) return "Please sign in.";
    if (status === 403) return "You do not have permission to perform this action.";
    if (status === 404) return "The requested resource was not found.";
    if (status === 409) return "The content was updated elsewhere. Please refresh and try again.";
    if (status === 422) return "Some submitted fields are invalid. Please check and try again.";
    if (status === 429) return "Too many requests. Please try again in a moment.";
    if (status >= 500) return USER_SERVICE_UNAVAILABLE_EN;
    return fallback;
  }
  if (status === 401) return "请先登录。";
  if (status === 403) return "您没有权限执行此操作。";
  if (status === 404) return "请求的内容不存在。";
  if (status === 409) return "内容已被更新，请刷新后重试。";
  if (status === 422) return "提交的信息有误，请检查后重试。";
  if (status === 429) return "操作过于频繁，请稍后再试。";
  if (status >= 500) return USER_SERVICE_UNAVAILABLE;
  return fallback;
}

/** Map API / network failures to copy safe for end users (no URLs, health, stack traces). */
export function userFacingApiError(
  error: unknown,
  fallback?: string,
  locale = "zh-CN",
): string {
  const isEn = !isChineseLocale(locale);
  const resolvedFallback =
    fallback ?? (isEn ? "Operation failed. Please try again." : "操作失败，请稍后重试。");
  const codeMap = isEn ? CODE_MESSAGES_EN : CODE_MESSAGES;

  if (error instanceof ApiError) {
    const detail = error.serverMessage?.trim();
    if (
      !isEn &&
      error.code &&
      CODE_PREFERS_SERVER_MESSAGE.has(error.code) &&
      detail &&
      !looksTechnical(detail) &&
      !looksForeign(detail)
    ) {
      return detail;
    }
    if (error.code && codeMap[error.code]) {
      return codeMap[error.code]!;
    }
    // Only text from the wire gets sanitized. With no server message the request never
    // reached our API, so the caller's domain fallback ("登录失败") would be a guess
    // about a request that was not refused — and `ApiError` has already picked copy that
    // says so.
    if (!detail) {
      if (isEn) {
        if (error.message === USER_SERVICE_UNAVAILABLE) return USER_SERVICE_UNAVAILABLE_EN;
        if (error.message === USER_UNREACHABLE) return USER_UNREACHABLE_EN;
      }
      return error.message;
    }
    if (!isEn && !looksTechnical(detail) && !looksForeign(detail)) {
      return detail;
    }
    return statusFallback(error.status, resolvedFallback, locale);
  }

  if (error instanceof Error) {
    const msg = error.message.trim();
    if (!msg || looksTechnical(msg) || (!isEn && looksForeign(msg))) {
      if (/failed to fetch|load failed|network/i.test(msg)) {
        return isEn ? USER_NETWORK_ERROR_EN : USER_NETWORK_ERROR;
      }
      return resolvedFallback;
    }
    if (isEn && !looksForeign(msg)) {
      return resolvedFallback;
    }
    return msg;
  }

  return resolvedFallback;
}

/** Resume export domain hints on top of generic sanitizer. */
export function userFacingExportError(error: unknown, locale = "zh-CN"): string {
  const isEn = !isChineseLocale(locale);
  const raw = error instanceof Error ? error.message : "";
  if (/no resume draft|no bilingual draft/i.test(raw)) {
    return isEn
      ? "No exportable draft yet. Please generate a preview before reviewing or exporting."
      : "还没有可导出的优化稿，请先成功生成预览后再审稿/导出。";
  }
  return userFacingApiError(
    error,
    isEn ? "Export failed. Please try again." : "导出失败，请稍后重试。",
    locale,
  );
}

/**
 * Sanitizer for an agent **error** string — a failure message, never a reply.
 */
export function userFacingAgentMessage(text: string, locale = "zh-CN"): string {
  const isEn = !isChineseLocale(locale);
  const trimmed = text.trim();
  if (!trimmed) return trimmed;
  if (!isEn && !looksTechnical(trimmed) && !looksForeign(trimmed)) {
    return trimmed;
  }
  if (
    /unavailable|provider|configured llm|multiple retries|rate limit|timeout/i.test(trimmed)
  ) {
    return isEn
      ? "JobCome is temporarily busy. Please try again in a moment."
      : "舟卡暂时忙不过来，请稍后再试或重新发送。";
  }
  return isEn
    ? "JobCome couldn't complete this reply. Please rephrase and try again."
    : "舟卡没能完成这次回复，请换个说法再试一次。";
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
    return !isChineseLocale(locale)
      ? "JobCome couldn't complete this reply. Please rephrase and try again."
      : "舟卡没能完成这次回复，请换个说法再试一次。";
  }
  return trimmed;
}

/** Elevate / bilingual preview. */
export function userFacingElevateError(error: unknown, locale = "zh-CN"): string {
  const isEn = !isChineseLocale(locale);
  if (error instanceof DOMException && error.name === "AbortError") {
    return isEn
      ? "Generation timed out and was cancelled. Click Regenerate to try again."
      : "生成时间过长，请求已取消。请点「重新生成」再试一次；若反复失败，可稍后再试。";
  }
  const raw = error instanceof Error ? error.message : "";
  if (/ECONNRESET|hang up|Failed to proxy|timeout|aborted/i.test(raw)) {
    return isEn
      ? "Preview request was interrupted. Click Regenerate to try again."
      : "预览请求中断。请点「重新生成」再试；中文稿若已生成过，导出仍可用上次成功的预览。";
  }
  return userFacingApiError(
    error,
    isEn ? "Optimization preview failed. Please try again." : "优化预览失败，请稍后重试。",
    locale,
  );
}
