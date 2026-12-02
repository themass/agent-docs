import { apiRequest } from './client';

export type ProfileSource = {
  id: string; file_name: string; parse_status: string; parse_phase?: string | null; parse_error?: string | null;
};
export type ProfileExperience = {
  id: string; company: string; title: string; start_date?: string | null; end_date?: string | null;
  location?: string | null; scope?: string | null; highlights?: string[];
};

export type Profile = {
  id: string; status: string; version: number; locale: string;
  payload: {
    contact: { name?: string | null; email?: string | null; phone?: string | null; location?: string | null };
    summary?: string | null;
    experiences?: ProfileExperience[];
    education?: { school: string; degree?: string | null; major?: string | null }[];
    skills?: { name: string }[];
  };
  sources: ProfileSource[];
};
export type ProfileListItem = {
  id: string; status: string; contact_name: string | null; summary_text: string | null; updated_at: string; is_active: boolean;
};
export type ProfileList = { profiles: ProfileListItem[]; active_profile_id: string | null };

export function listProfiles(): Promise<ProfileList> { return apiRequest<ProfileList>('/profiles'); }
export function getProfile(id: string): Promise<Profile> { return apiRequest<Profile>(`/profiles/${encodeURIComponent(id)}`); }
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
  const payload = {
    ...profile.payload,
    contact: { ...profile.payload.contact, ...contact },
    summary: summary.trim() || null,
  };
  return apiRequest<Profile>(`/profiles/${encodeURIComponent(profileId)}`, {
    method: 'PATCH',
    body: JSON.stringify({ payload, expected_version: profile.version }),
  });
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
