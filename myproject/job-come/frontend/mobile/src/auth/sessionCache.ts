import * as SecureStore from 'expo-secure-store';

/**
 * Last known display state of the signed-in account: the name the home screen greets with and
 * the profile the tabs open on. Only display data — the session cookie itself stays in
 * cookieStore, and every request is still authorised by the server. Cached so a cold start can
 * show the app immediately instead of waiting seconds for /auth/context on this network; a 401
 * clears it along with the cookie.
 */
const CACHE_KEY = 'jc.native.session-view.v1';

export type CachedSession = {
  userId: string;
  email: string;
  displayName: string | null;
  activeProfileId: string | null;
  profileName: string | null;
};

export async function readCachedSession(): Promise<CachedSession | null> {
  try {
    const stored = await SecureStore.getItemAsync(CACHE_KEY);
    if (!stored) return null;
    const parsed: unknown = JSON.parse(stored);
    if (!parsed || typeof parsed !== 'object') return null;
    const value = parsed as Record<string, unknown>;
    if (typeof value.userId !== 'string' || typeof value.email !== 'string') return null;
    return {
      userId: value.userId,
      email: value.email,
      displayName: typeof value.displayName === 'string' ? value.displayName : null,
      activeProfileId: typeof value.activeProfileId === 'string' ? value.activeProfileId : null,
      profileName: typeof value.profileName === 'string' ? value.profileName : null,
    };
  } catch {
    await SecureStore.deleteItemAsync(CACHE_KEY).catch(() => {});
    return null;
  }
}

export async function writeCachedSession(session: CachedSession): Promise<void> {
  try {
    // The profile name arrives from a different request than auth, so a write that has nothing
    // to say about it keeps the one already cached instead of wiping it.
    const previous = await readCachedSession();
    const merged: CachedSession = { ...session, profileName: session.profileName ?? previous?.profileName ?? null };
    await SecureStore.setItemAsync(CACHE_KEY, JSON.stringify(merged));
  } catch { /* A failed cache only costs the next cold start its head start. */ }
}

/** Remember the active profile's contact name for the next cold start's first frame. */
export async function rememberProfileName(name: string): Promise<void> {
  const clean = name.trim();
  if (!clean) return;
  const previous = await readCachedSession();
  if (!previous || previous.profileName === clean) return;
  await writeCachedSession({ ...previous, profileName: clean });
}

/** The name alone, for a screen that only needs the greeting. */
export async function readCachedProfileName(): Promise<string | null> {
  return (await readCachedSession())?.profileName ?? null;
}

export async function clearCachedSession(): Promise<void> {
  await SecureStore.deleteItemAsync(CACHE_KEY).catch(() => {});
}
