import type { Profile, ProfilePayload } from '../api/profileApi';

/**
 * Profile edit state, ported from the web `lib/profile-draft.ts`. The PATCH sends the whole
 * payload with `expected_version`, so the editor must answer three questions exactly like the
 * web app does, or an app save quietly destroys what another device changed:
 *   - is there anything to save (dirty) — computed against the *base*, never the last response;
 *   - did the server hand back a newer copy (conflict) — keep the user's typing, show the clash;
 *   - did a read only re-sign the photo URL — adopt that without treating it as someone else's edit.
 */
export type ProfileDraft = {
  base: Profile;
  payload: ProfilePayload;
  conflict: Profile | null;
};

export const samePayload = (a: ProfilePayload, b: ProfilePayload) => JSON.stringify(a) === JSON.stringify(b);

export const draftIsDirty = (draft: ProfileDraft) => !samePayload(draft.payload, draft.base.payload);

export const createProfileDraft = (profile: Profile): ProfileDraft => ({
  base: profile, payload: profile.payload, conflict: null,
});

/** Photo URLs are refreshed on reads; photo writes have a separate endpoint. Only this field
 * may be adopted without rebasing the user's unsaved career facts. */
function withoutPhoto(payload: ProfilePayload) {
  return { ...payload, contact: { ...payload.contact, photo: undefined } };
}

export function receiveProfile(draft: ProfileDraft, incoming: Profile): ProfileDraft {
  if (incoming.id !== draft.base.id) return createProfileDraft(incoming);
  if (incoming.version < Math.max(draft.base.version, draft.conflict?.version ?? 0)) return draft;
  if (incoming.version === draft.base.version && samePayload(incoming.payload, draft.base.payload)) return draft;
  if (!draftIsDirty(draft)) return createProfileDraft(incoming);
  if (samePayload(withoutPhoto(incoming.payload), withoutPhoto(draft.base.payload))) {
    return {
      base: incoming,
      payload: { ...draft.payload, contact: { ...draft.payload.contact, photo: incoming.payload.contact.photo } },
      conflict: draft.conflict,
    };
  }
  return { ...draft, conflict: incoming };
}

export function acknowledgeSave(draft: ProfileDraft, submitted: ProfilePayload, saved: Profile): ProfileDraft {
  if (saved.id !== draft.base.id || saved.version < draft.base.version) return draft;
  // Edits typed while the request was in flight belong to the next save, not to the
  // response. Never erase them with the older submitted snapshot.
  return {
    base: saved,
    payload: samePayload(draft.payload, submitted) ? saved.payload : draft.payload,
    conflict: draft.conflict && draft.conflict.version > saved.version ? draft.conflict : null,
  };
}

/** The shape actually sent: blank scope strings become null, blank bullet lines drop out.
 * Everything this function does not touch — links, photo, evidence_answers, constraints,
 * preferences, meta, i18n — travels back exactly as the server sent it. */
export function cleanProfileDraft(payload: ProfilePayload): ProfilePayload {
  return {
    ...payload,
    experiences: (payload.experiences ?? []).map((exp) => ({
      ...exp,
      scope: (exp.scope ?? '').trim() || null,
      highlights: (exp.highlights ?? []).map((line) => line.trim()).filter(Boolean),
    })),
    projects: (payload.projects ?? []).map((project) => ({
      ...project,
      scope: (project.scope ?? '').trim() || null,
      highlights: (project.highlights ?? []).map((line) => line.trim()).filter(Boolean),
    })),
  };
}

/** Entity ids for entries the user adds. The server treats these as opaque strings (web uses
 * the same `exp_`/`edu_`/`proj_` prefixes via crypto.randomUUID, which Hermes does not have). */
export function newEntityId(prefix: 'exp' | 'edu' | 'proj'): string {
  return `${prefix}_${Date.now().toString(36)}${Math.random().toString(36).slice(2, 10)}`;
}
