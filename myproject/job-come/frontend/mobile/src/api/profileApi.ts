import { apiRequest } from './client';

export type ProfileSource = {
  id: string; file_name: string; parse_status: string; parse_phase?: string | null; parse_error?: string | null;
};

/** The headshot, as the server stores it. `download_url` is re-signed on every read, so it must
 * never be treated as an editable field — the editor passes the photo block through untouched. */
export type ProfilePhoto = {
  storage_key?: string | null; download_url?: string | null; mime_type?: string | null;
  width?: number | null; height?: number | null; enabled?: boolean; show_in_bilingual?: boolean;
};
export type ProfileLink = { type: string; url: string };

export type ProfileExperience = {
  id: string; company: string; title: string; start_date: string; end_date?: string | null;
  location?: string | null; scope?: string | null;
  highlights?: string[]; skills?: string[]; confidence?: string;
};
export type ProfileEducation = {
  id: string; school: string; degree?: string | null; major?: string | null;
  start_date?: string | null; end_date?: string | null; confidence?: string;
};
export type ProfileSkill = { name: string; level?: string | null; evidence?: string[] };
export type ProfileProject = {
  id: string; name: string; role?: string | null; start_date?: string | null; end_date?: string | null;
  description?: string | null; scope?: string | null; highlights?: string[]; confidence?: string;
};

/** The editable document behind one profile. Kept aligned with `schemas/profile_payload.py`: a
 * PATCH sends the whole payload back, so every section this type omits is a section the app
 * would silently drop on save. `constraints`, `preferences`, `meta`, `i18n` and
 * `evidence_answers` are carried through untouched (`Record<string, unknown>`) — the app does
 * not edit them, but it must preserve them. */
export type ProfilePayload = {
  contact: {
    name?: string | null; email?: string | null; phone?: string | null; location?: string | null;
    links?: ProfileLink[]; photo?: ProfilePhoto;
  };
  summary?: string | null;
  experiences?: ProfileExperience[];
  education?: ProfileEducation[];
  skills?: ProfileSkill[];
  projects?: ProfileProject[];
  evidence_answers?: unknown[];
  constraints?: Record<string, unknown>;
  preferences?: Record<string, unknown>;
  meta?: Record<string, unknown>;
  i18n?: Record<string, unknown>;
};

export type Profile = {
  id: string; status: string; version: number; locale: string;
  payload: ProfilePayload;
  sources: ProfileSource[];
};
export type ProfileListItem = {
  id: string; status: string; contact_name: string | null; summary_text: string | null; updated_at: string; is_active: boolean;
};
export type ProfileList = { profiles: ProfileListItem[]; active_profile_id: string | null };

export function listProfiles(): Promise<ProfileList> { return apiRequest<ProfileList>('/profiles'); }
export function getProfile(id: string): Promise<Profile> { return apiRequest<Profile>(`/profiles/${encodeURIComponent(id)}`); }

/**
 * Save the whole payload. The server checks `expected_version` and refuses a stale write with
 * 409 `version_conflict` instead of overwriting a newer copy from another device, so callers
 * must handle that case rather than assume the save landed.
 */
export function updateProfilePayload(
  profileId: string,
  payload: ProfilePayload,
  expectedVersion: number,
): Promise<Profile> {
  return apiRequest<Profile>(`/profiles/${encodeURIComponent(profileId)}`, {
    method: 'PATCH',
    body: JSON.stringify({ payload, expected_version: expectedVersion }),
  });
}

/**
 * Save the contact block and summary. The server takes the whole payload and checks
 * expected_version, so the untouched sections are sent back as they came and a stale write
 * is refused (409) instead of overwriting a newer copy from another device.
 */
export function updateProfileContact(
  profileId: string,
  profile: Profile,
  contact: { name: string; email: string; phone: string; location: string },
  summary: string,
): Promise<Profile> {
  const payload: ProfilePayload = {
    ...profile.payload,
    contact: { ...profile.payload.contact, ...contact },
    summary: summary.trim() || null,
  };
  return updateProfilePayload(profileId, payload, profile.version);
}

export function activateProfile(id: string): Promise<Profile> {
  return apiRequest<Profile>(`/profiles/${encodeURIComponent(id)}/activate`, { method: 'POST' });
}

const MAX_UPLOAD_BYTES = 15 * 1024 * 1024;
const MIME_BY_EXTENSION: Record<string, string> = {
  pdf: 'application/pdf', doc: 'application/msword',
  docx: 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
  txt: 'text/plain', png: 'image/png', jpg: 'image/jpeg', jpeg: 'image/jpeg', webp: 'image/webp',
};

export async function uploadResume(asset: { uri: string; name: string; size?: number | null; mimeType?: string | null }): Promise<Profile> {
  if (asset.size != null && asset.size > MAX_UPLOAD_BYTES) throw new Error('文件超过 15 MB，请压缩后再上传。');
  const extension = asset.name.split('.').pop()?.toLowerCase() ?? '';
  const mimeType = asset.mimeType || MIME_BY_EXTENSION[extension] || 'application/octet-stream';
  if (!MIME_BY_EXTENSION[extension]) throw new Error('请上传 PDF、Word、TXT 或 JPG/PNG/WebP 简历文件。');
  const form = new FormData();
  const filePart = { uri: asset.uri, name: asset.name, type: mimeType } as unknown as Blob;
  form.append('file', filePart);
  return apiRequest<Profile>('/profiles/upload', { method: 'POST', body: form });
}
