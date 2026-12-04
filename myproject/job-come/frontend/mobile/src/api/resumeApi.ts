import { fetch as expoFetch } from 'expo/fetch';
import { readCookieHeader, updateCookiesFromResponse } from '../auth/cookieStore';
import type { MessageKey } from '../i18n/types';
import { t } from '../i18n/translate';
import { apiRequest, apiRequestText } from './client';

const API_BASE = process.env.EXPO_PUBLIC_API_BASE_URL?.replace(/\/$/, '');

/** One rewrite the elevation made: the user's own words, the new words, and why.
 * `techniques` is the server's classification of the move (quantified, outcome, ownership, ...);
 * `needs_defense` marks a claim the user must be ready to back up in an interview. */
export type ElevationEntry = {
  field_path: string;
  source_text: string;
  written_text: string;
  needs_defense?: boolean;
  techniques?: string[];
};

/** A generated resume draft: the optimized content, separate from the profile it came from. */
export type ResumeDraft = {
  id: string;
  profile_id: string;
  profile_version: number;
  elevation_level: string;
  locale: string;
  template_id: string;
  sections: Record<string, unknown>;
  reviewer_status: string;
  created_at: string;
  /** Always [] for a bilingual draft: the diff is written against the source track. */
  elevation_map?: ElevationEntry[];
  /** True when the confirmed profile is newer than the draft: regenerate before exporting. */
  draft_behind_profile?: boolean;
};

export type ElevatePreview = {
  draft: ResumeDraft;
  html: string;
  coverage?: Record<string, unknown> | null;
  diagnostics?: Record<string, unknown> | null;
};

export type ExportFormat = 'pdf' | 'docx' | 'html';

export type ExportJob = {
  id: string;
  status: 'pending' | 'processing' | 'done' | 'failed';
  format: string;
  download_url: string | null;
  error_message: string | null;
};

export type ElevationLevel = 'conservative' | 'standard' | 'elevated';

export type ResumeTrack = 'zh-CN' | 'en-US' | 'zh-en';

export function elevateProfile(
  profileId: string,
  elevationLevel: ElevationLevel = 'elevated',
  locale: ResumeTrack = 'zh-CN',
): Promise<ResumeDraft> {
  return apiRequest<ResumeDraft>(
    `/profiles/${encodeURIComponent(profileId)}/elevate?elevation_level=${elevationLevel}&locale=${locale}`,
    { method: 'POST' },
  );
}

/**
 * The non-streaming preview. The web client uses the SSE stream for staged progress; the app
 * shows its own staged copy instead, which keeps this request one plain call. Generation takes
 * tens of seconds, so callers must treat it as a long task, not a form submit.
 */
export function getElevatePreview(
  profileId: string,
  elevationLevel: ElevationLevel = 'elevated',
  locale: ResumeTrack = 'zh-CN',
  force = false,
): Promise<ElevatePreview> {
  return apiRequest<ElevatePreview>(
    `/profiles/${encodeURIComponent(profileId)}/elevate/preview?elevation_level=${elevationLevel}&locale=${locale}&force=${force ? 'true' : 'false'}`,
  );
}

/** The five real stages the server reports; only its events advance them.
 * Labels are message keys so the progress list follows the UI language. */
export const PREVIEW_STAGES = [
  { id: 'read', labelKey: 'elevate.previewStages.read' },
  { id: 'generate', labelKey: 'elevate.previewStages.generate' },
  { id: 'save', labelKey: 'elevate.previewStages.save' },
  { id: 'render', labelKey: 'elevate.previewStages.render' },
  { id: 'audit', labelKey: 'elevate.previewStages.audit' },
] as const satisfies readonly { id: string; labelKey: MessageKey }[];
export type PreviewStage = (typeof PREVIEW_STAGES)[number]['id'];
export type PreviewProgress = Partial<Record<PreviewStage, 'running' | 'done'>>;

/** A stage frame the server sends, and the terminal frame that carries the result.
 * `stream_operation` emits this shape for every long operation, so preview and export review
 * parse identically. `status` is also `unavailable` — the reviewer being down is reported, not
 * hidden as a pass. */
type ProgressFrame = { type: string; stage?: string; status?: string; message?: string; code?: string };

/**
 * One SSE GET to a `stream_operation` endpoint: carry the session cookie, report each stage as
 * it starts and finishes, return the result frame. Generation runs for tens of seconds and the
 * server names the stage it is actually in; a spinner that lies about where a long job stands
 * is how users end up killing a request that was nearly done.
 */
async function streamOperation<T>(
  path: string,
  params: URLSearchParams,
  onStage: (stage: string, status: string) => void,
  signal?: AbortSignal,
): Promise<T> {
  if (!API_BASE) throw new Error(t('errors.apiBaseShort'));
  const headers = new Headers({ Accept: 'text/event-stream' });
  const cookie = await readCookieHeader();
  if (cookie) headers.set('Cookie', cookie);

  const response = await expoFetch(`${API_BASE}${path}?${params}`, { headers, signal });
  await updateCookiesFromResponse(response.headers as unknown as Headers);
  if (!response.ok) throw new Error(t('errors.requestFailedRetry', { status: response.status }));
  const stream = response.body;
  if (!stream) throw new Error(t('errors.noData'));

  const reader = stream.getReader();
  const decoder = new TextDecoder();
  let buffer = '';
  const frame = (text: string): T | undefined => {
    const data = text.split('\n').filter((line) => line.startsWith('data:')).map((line) => line.slice(5).trimStart()).join('\n');
    if (!data) return undefined;
    const event = JSON.parse(data) as ProgressFrame & { data?: T };
    if (event.type === 'progress' && event.stage && event.status) onStage(event.stage, event.status);
    if (event.type === 'error') throw new Error(event.message || t('errors.taskFailed'));
    if (event.type === 'result') return event.data;
    return undefined;
  };

  try {
    while (true) {
      const { done, value } = await reader.read();
      buffer += decoder.decode(value, { stream: !done }).replace(/\r\n/g, '\n');
      let split: number;
      while ((split = buffer.indexOf('\n\n')) >= 0) {
        const result = frame(buffer.slice(0, split));
        buffer = buffer.slice(split + 2);
        if (result !== undefined) return result;
      }
      if (done) {
        const result = frame(buffer);
        if (result !== undefined) return result;
        throw new Error(t('errors.connectionLost'));
      }
    }
  } finally {
    await reader.cancel().catch(() => {});
  }
}

/**
 * Preview over the SSE stream instead of the plain endpoint.
 */
export async function streamElevatePreview(
  profileId: string,
  options: {
    elevationLevel?: ElevationLevel;
    locale?: ResumeTrack;
    force?: boolean;
    onProgress?: (progress: PreviewProgress) => void;
    signal?: AbortSignal;
  } = {},
): Promise<ElevatePreview> {
  const params = new URLSearchParams({
    elevation_level: options.elevationLevel ?? 'elevated',
    locale: options.locale ?? 'zh-CN',
    force: options.force ? 'true' : 'false',
  });
  const progress: PreviewProgress = {};
  return streamOperation<ElevatePreview>(
    `/profiles/${encodeURIComponent(profileId)}/elevate/preview/stream`,
    params,
    (stage, status) => {
      const key = stage as PreviewStage;
      if (PREVIEW_STAGES.some((s) => s.id === key) && status !== 'done' && progress[key] === 'done') return;
      progress[key] = status === 'done' ? 'done' : 'running';
      options.onProgress?.({ ...progress });
    },
    options.signal,
  );
}

/** The four real stages of the export review, as the server reports them. */
export const REVIEW_STAGES = [
  { id: 'read', labelKey: 'elevate.reviewStages.read' },
  { id: 'rules', labelKey: 'elevate.reviewStages.rules' },
  { id: 'model', labelKey: 'elevate.reviewStages.model' },
  { id: 'save', labelKey: 'elevate.reviewStages.save' },
] as const satisfies readonly { id: string; labelKey: MessageKey }[];
export type ReviewStage = (typeof REVIEW_STAGES)[number]['id'];
export type ReviewProgress = Partial<Record<ReviewStage, 'running' | 'done' | 'unavailable'>>;

export type ReviewIssue = { severity: string; field: string; message: string };

/** `status` is passed | failed | unavailable. `can_export` is always true — the gate the UI
 * honours is `blocking_issue_count`, and a review that could not run must not block a download. */
export type QualityReview = {
  draft_id: string;
  status: 'passed' | 'failed' | 'unavailable';
  reviewed: boolean;
  notes: string[];
  issues: ReviewIssue[];
  blocking_issue_count: number;
  can_export: boolean;
  diagnostics?: Record<string, unknown> | null;
  coverage?: {
    source_highlights: number;
    covered: number;
    draft_bullets: number;
    ratio: number;
    projects_missing: boolean;
    dropped: { where: string; text: string; origin?: string; best_match?: string }[];
    notes?: string[];
  } | null;
};

/**
 * The review that runs before a download. It costs nothing and consumes no quota; the download
 * itself does. A dropped career fact (`coverage.dropped`) is shown even when the review passes,
 * because "did it keep my career" is the question users actually complain about.
 */
export async function streamExportReview(
  profileId: string,
  options: {
    elevationLevel?: ElevationLevel;
    locale?: ResumeTrack;
    draftId?: string | null;
    onProgress?: (progress: ReviewProgress) => void;
    signal?: AbortSignal;
  } = {},
): Promise<QualityReview> {
  const params = new URLSearchParams({
    elevation_level: options.elevationLevel ?? 'elevated',
    locale: options.locale ?? 'zh-CN',
  });
  if (options.draftId) params.set('draft_id', options.draftId);
  const progress: ReviewProgress = {};
  return streamOperation<QualityReview>(
    `/profiles/${encodeURIComponent(profileId)}/export/review/stream`,
    params,
    (stage, status) => {
      const key = stage as ReviewStage;
      if (!REVIEW_STAGES.some((s) => s.id === key)) return;
      progress[key] = status === 'running' ? 'running' : status === 'unavailable' ? 'unavailable' : 'done';
      options.onProgress?.({ ...progress });
    },
    options.signal,
  );
}

export function exportProfile(
  profileId: string,
  options: {
    format?: ExportFormat;
    locale?: ResumeTrack;
    elevationLevel?: ElevationLevel;
    draftId?: string | null;
  } = {},
): Promise<ExportJob> {
  return apiRequest<ExportJob>(`/profiles/${encodeURIComponent(profileId)}/export`, {
    method: 'POST',
    body: JSON.stringify({
      format: options.format ?? 'pdf',
      locale: options.locale ?? 'zh-CN',
      elevation_level: options.elevationLevel ?? 'elevated',
      draft_id: options.draftId ?? null,
    }),
  });
}

/** Poll this until status leaves pending/processing; completed carries download_url. */
export function getExportJob(exportId: string): Promise<ExportJob> {
  return apiRequest<ExportJob>(`/profiles/exports/${encodeURIComponent(exportId)}`);
}

/** One optimised draft the user has produced, with the files exported from it.
 * Mirrors ResumeVersionItem on the server (schemas/resume_version.py). */
export type ResumeVersionExport = {
  id: string;
  format: string;
  status: string;
  completed_at: string | null;
  download_url: string | null;
  error_message: string | null;
};
export type ResumeVersionItem = {
  id: string;
  created_at: string;
  /** Null for a generic, not job-targeted, version. */
  job: { id: string; title: string; company: string } | null;
  elevation_level: string;
  locale: string;
  template_id: string;
  reviewer_status: string;
  exports: ResumeVersionExport[];
};
/** Grouped by profile, newest first within a group. */
export type ResumeVersionGroup = {
  profile_id: string;
  contact_name: string | null;
  is_active: boolean;
  versions: ResumeVersionItem[];
};

export function listResumeVersions(): Promise<{ groups: ResumeVersionGroup[] }> {
  return apiRequest('/resume-versions');
}

/** Server-rendered HTML of one version. Fetched here, not by pointing a WebView at the URL:
 * the endpoint needs the session cookie, which the WebView's own network stack would not send. */
export function getResumeVersionHtml(draftId: string): Promise<string> {
  return apiRequestText(`/resume-versions/${encodeURIComponent(draftId)}/html`);
}

export function deleteResumeVersion(draftId: string): Promise<void> {
  return apiRequest<void>(`/resume-versions/${encodeURIComponent(draftId)}`, { method: 'DELETE' });
}
