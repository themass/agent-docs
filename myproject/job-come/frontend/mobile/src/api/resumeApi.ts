import { fetch as expoFetch } from 'expo/fetch';
import { readCookieHeader, updateCookiesFromResponse } from '../auth/cookieStore';
import { apiRequest } from './client';

const API_BASE = process.env.EXPO_PUBLIC_API_BASE_URL?.replace(/\/$/, '');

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

/** The five real stages the server reports; only its events advance them. */
export const PREVIEW_STAGES = [
  { id: 'read', label: '读取最新档案与写作选项' },
  { id: 'generate', label: '生成内容并保留已确认文字' },
  { id: 'save', label: '保存预览稿' },
  { id: 'render', label: '渲染预览' },
  { id: 'audit', label: '检查内容覆盖与篇幅' },
] as const;
export type PreviewStage = (typeof PREVIEW_STAGES)[number]['id'];
export type PreviewProgress = Partial<Record<PreviewStage, 'running' | 'done'>>;

/**
 * Preview over the SSE stream instead of the plain endpoint: generation runs for tens of
 * seconds, and the server names the stage it is actually in. A spinner that lies about where
 * a long job stands is how users end up killing a request that was nearly done.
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
  if (!API_BASE) throw new Error('请设置 EXPO_PUBLIC_API_BASE_URL。');
  const headers = new Headers({ Accept: 'text/event-stream' });
  const cookie = await readCookieHeader();
  if (cookie) headers.set('Cookie', cookie);

  const params = new URLSearchParams({
    elevation_level: options.elevationLevel ?? 'elevated',
    locale: options.locale ?? 'zh-CN',
    force: options.force ? 'true' : 'false',
  });
  const response = await expoFetch(`${API_BASE}/profiles/${encodeURIComponent(profileId)}/elevate/preview/stream?${params}`, { headers, signal: options.signal });
  await updateCookiesFromResponse(response.headers as unknown as Headers);
  if (!response.ok) throw new Error(`优化失败（${response.status}），请稍后再试。`);
  const stream = response.body;
  if (!stream) throw new Error('没有收到数据，请重试。');

  const reader = stream.getReader();
  const decoder = new TextDecoder();
  let buffer = '';
  const progress: PreviewProgress = {};
  const frame = (text: string): ElevatePreview | undefined => {
    const data = text.split('\n').filter((line) => line.startsWith('data:')).map((line) => line.slice(5).trimStart()).join('\n');
    if (!data) return undefined;
    const event = JSON.parse(data) as { type: string; stage?: PreviewStage; status?: 'running' | 'done'; message?: string; data?: ElevatePreview };
    if (event.type === 'progress' && event.stage && event.status && progress[event.stage] !== 'done') {
      progress[event.stage] = event.status;
      options.onProgress?.({ ...progress });
    }
    if (event.type === 'error') throw new Error(event.message || '优化失败，请重试。');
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
        if (result) return result;
      }
      if (done) {
        const result = frame(buffer);
        if (result) return result;
        throw new Error('连接中断，未收到结果，请重试。');
      }
    }
  } finally {
    await reader.cancel().catch(() => {});
  }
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

/** The versions this user already generated, for "download an earlier one". */
export type ResumeVersionSummary = Pick<ResumeDraft, 'id' | 'profile_id' | 'profile_version' | 'elevation_level' | 'locale' | 'template_id' | 'created_at'>;

export function listResumeVersions(): Promise<{ versions: ResumeVersionSummary[] }> {
  return apiRequest('/resume-versions');
}
