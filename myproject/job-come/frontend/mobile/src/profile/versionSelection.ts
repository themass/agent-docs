import { getResumeVersionHtml } from '../api/resumeApi';

/**
 * The draft a user has selected as "the resume I'm looking at". The versions page writes it
 * when a row is tapped; the 简历 tab observes it so the tab's detail switches to that version's
 * content ("点击某个版本的简历，选中了之后，简历详情应该切换到对应的版本简历").
 *
 * Kept out of SecureStore on purpose: this is a view choice, not a credential. It is a module
 * variable with a listener set rather than AsyncStorage because it is process-lifetime state
 * that every screen reads synchronously at mount.
 */
let selectedVersionId: string | null = null;
const listeners = new Set<(id: string | null) => void>();

export function getSelectedVersionId(): string | null {
  return selectedVersionId;
}

export function setSelectedVersionId(id: string | null): void {
  if (selectedVersionId === id) return;
  selectedVersionId = id;
  for (const listener of listeners) listener(id);
}

export function subscribeVersionSelection(listener: (id: string | null) => void): () => void {
  listeners.add(listener);
  return () => { listeners.delete(listener); };
}

/** The server-rendered HTML of one version, already fetched with the session cookie. The
 * WebView renders this string instead of being pointed at the URL: the endpoint needs the
 * cookie, which the WebView's own network stack would not send. */
export function fetchVersionHtml(draftId: string): Promise<string> {
  return getResumeVersionHtml(draftId);
}
