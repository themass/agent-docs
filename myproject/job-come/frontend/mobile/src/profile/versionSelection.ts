import { getResumeVersionHtml } from '../api/resumeApi';

/**
 * The draft a user has selected as "the resume I'm looking at". The 简历 tab reads this so that
 * tapping a version on the versions page switches the detail to that version's content, and a
 * freshly generated version shows first (newest = latest), which is what the user expects when
 * they say "修改之后这个版本应该放到最上面是最新版本".
 *
 * Kept out of SecureStore on purpose: this is a view choice, not a credential.
 */
const STORE_KEY = 'jc_selected_version';
let selectedVersionId: string | null = null;

export function getSelectedVersionId(): string | null {
  return selectedVersionId;
}

export function setSelectedVersionId(id: string | null): void {
  selectedVersionId = id;
}

/** The server-rendered HTML of one version, already fetched with the session cookie. The
 * WebView renders this string instead of being pointed at the URL: the endpoint needs the
 * cookie, which the WebView's own network stack would not send. */
export function fetchVersionHtml(draftId: string): Promise<string> {
  return getResumeVersionHtml(draftId);
}
