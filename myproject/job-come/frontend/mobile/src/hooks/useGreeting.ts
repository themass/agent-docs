import { useCallback, useEffect, useState } from 'react';
import { listProfiles } from '../api/profileApi';
import { readCachedProfileName } from '../auth/sessionCache';
import { useI18n } from '../i18n';
import type { MessageKey } from '../i18n/types';

/**
 * The name the app greets you with. A JobCome account is an email, and the optional display
 * name may be blank or not a name at all (one account had a password-like string there), so
 * the resume profile's own contact name is the trustworthy source. Cached at module level:
 * the resume tab asks for the same list, and the home screen must not pay for it twice.
 */
let cached: { id: string; name: string } | null = null;
let inflight: Promise<boolean> | null = null;

/** Resolves true when the profile list answered, false when the request failed. The greeting
 * itself may still come from the cached name; callers retry only when nothing was cached. */
function load(): Promise<boolean> {
  if (cached) return Promise.resolve(true);
  if (inflight) return inflight;
  inflight = listProfiles()
    .then((result) => {
      const active = result.profiles.find((item) => item.id === result.active_profile_id) ?? result.profiles[0];
      const name = active?.contact_name?.trim() ?? '';
      if (name && active) cached = { id: active.id, name };
      return true;
    })
    .catch(() => false)
    .finally(() => { inflight = null; });
  return inflight;
}

export function greetFromProfileName(name: string): void {
  const clean = name.trim();
  if (clean) cached = { id: 'set', name: clean };
}

export function useGreeting(activeProfileId: string | null, displayName: string | null | undefined): {
  greeting: string;
  failed: boolean;
  retry: () => void;
} {
  const { t } = useI18n();
  const [profileName, setProfileName] = useState<string | null>(() => cached?.name ?? null);
  const [failed, setFailed] = useState(false);
  const [attempt, setAttempt] = useState(0);

  // The resume tab may already know the name; the local session cache knows it from the previous
  // run. Both avoid a network round trip for a greeting. setState stays in the async callbacks.
  useEffect(() => {
    let mounted = true;
    if (cached) return () => { mounted = false; };
    void (async () => {
      const stored = await readCachedProfileName();
      if (!mounted) return;
      if (stored) {
        cached = { id: 'cache', name: stored };
        setProfileName(stored);
      }
      const ok = await load();
      if (!mounted) return;
      if (ok && cached) setProfileName(cached.name);
      // Only surface a failure when no cached name can carry the greeting.
      setFailed(!ok && !cached);
    })();
    return () => { mounted = false; };
  }, [activeProfileId, attempt]);

  const retry = useCallback(() => { setFailed(false); setAttempt((value) => value + 1); }, []);

  const name = pickName(profileName, displayName);
  const timeOfDay = t(timeOfDayKey());
  return {
    greeting: name
      ? t('greeting.named', { name, timeOfDay })
      : t('greeting.anonymous', { timeOfDay }),
    failed,
    retry,
  };
}

function pickName(profileName: string | null, displayName: string | null | undefined): string | null {
  const candidate = (profileName ?? displayName ?? '').trim();
  // A credential-shaped display name (email/@, long token) must never greet the user.
  if (!candidate || candidate.includes('@') || candidate.length > 24) return null;
  return candidate.split(/\s+/)[0];
}

function timeOfDayKey(now = new Date()): MessageKey {
  const hour = now.getHours();
  if (hour < 5) return 'greeting.night';
  if (hour < 11) return 'greeting.morning';
  if (hour < 13) return 'greeting.noon';
  if (hour < 18) return 'greeting.afternoon';
  if (hour < 23) return 'greeting.evening';
  return 'greeting.night';
}
