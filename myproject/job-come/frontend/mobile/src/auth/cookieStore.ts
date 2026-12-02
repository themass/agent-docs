import * as SecureStore from 'expo-secure-store';

const STORAGE_KEY = 'jc.native.cookies.v1';
type CookieName = 'jc_session' | 'jc_guest';
type CookieMap = Partial<Record<CookieName, string>>;
const COOKIE_NAMES: CookieName[] = ['jc_session', 'jc_guest'];

/** True when a stored session or guest cookie exists, without exposing its value. */
export async function hasStoredCookie(): Promise<boolean> {
  const cookies = await readCookies();
  return Boolean(cookies.jc_session || cookies.jc_guest);
}

async function readCookies(): Promise<CookieMap> {
  const stored = await SecureStore.getItemAsync(STORAGE_KEY);
  if (!stored) return {};
  try {
    const parsed: unknown = JSON.parse(stored);
    if (!parsed || typeof parsed !== 'object') return {};
    const value = parsed as Record<string, unknown>;
    return Object.fromEntries(COOKIE_NAMES
      .filter((name) => typeof value[name] === 'string' && value[name])
      .map((name) => [name, value[name]])) as CookieMap;
  } catch {
    await SecureStore.deleteItemAsync(STORAGE_KEY);
    return {};
  }
}

export async function readCookieHeader(): Promise<string | null> {
  const cookies = await readCookies();
  const values = COOKIE_NAMES.filter((name) => cookies[name]).map((name) => `${name}=${cookies[name]}`);
  return values.length ? values.join('; ') : null;
}

function responseCookies(headers: Headers): string[] {
  const extended = headers as Headers & { getSetCookie?: () => string[] };
  if (typeof extended.getSetCookie === 'function') return extended.getSetCookie();
  const combined = headers.get('set-cookie');
  return combined ? combined.split(/,(?=\s*(?:jc_session|jc_guest)=)/i) : [];
}

export async function updateCookiesFromResponse(headers: Headers): Promise<void> {
  const updates = responseCookies(headers);
  if (!updates.length) return;
  const cookies = await readCookies();
  for (const header of updates) {
    const match = /^\s*(jc_session|jc_guest)=([^;]*)(.*)$/i.exec(header);
    if (!match) continue;
    const name = match[1].toLowerCase() as CookieName;
    const value = match[2].trim();
    const attrs = match[3];
    const expired = /(?:^|;)\s*max-age\s*=\s*0\b/i.test(attrs)
      || /(?:^|;)\s*expires\s*=\s*thu,\s*01 jan 1970/i.test(attrs);
    if (!value || expired) delete cookies[name];
    else cookies[name] = value;
  }
  if (Object.keys(cookies).length) await SecureStore.setItemAsync(STORAGE_KEY, JSON.stringify(cookies));
  else await SecureStore.deleteItemAsync(STORAGE_KEY);
}

export async function clearCookies(): Promise<void> {
  await SecureStore.deleteItemAsync(STORAGE_KEY);
}
