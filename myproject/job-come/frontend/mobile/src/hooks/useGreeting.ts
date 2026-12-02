import { useEffect, useState } from 'react';
import { listProfiles } from '../api/profileApi';
import { readCachedProfileName } from '../auth/sessionCache';

/**
 * The name the app greets you with. A JobCome account is an email, and the optional display
 * name may be blank or not a name at all (one account had a password-like string there), so
 * the resume profile's own contact name is the trustworthy source. Cached at module level:
 * the resume tab asks for the same list, and the home screen must not pay for it twice.
 */
let cached: { id: string; name: string } | null = null;
let inflight: Promise<void> | null = null;

function load(): Promise<void> {
  if (cached) return Promise.resolve();
  if (inflight) return inflight;
  inflight = listProfiles()
    .then((result) => {
      const active = result.profiles.find((item) => item.id === result.active_profile_id) ?? result.profiles[0];
      const name = active?.contact_name?.trim() ?? '';
      if (name && active) cached = { id: active.id, name };
    })
    .catch(() => { /* The greeting falls back; failures elsewhere still report. */ })
    .finally(() => { inflight = null; });
  return inflight;
}

export function greetFromProfileName(name: string): void {
  const clean = name.trim();
  if (clean) cached = { id: 'set', name: clean };
}

export function useGreeting(activeProfileId: string | null, displayName: string | null | undefined): string {
  const [profileName, setProfileName] = useState<string | null>(() => cached?.name ?? null);

  // The resume tab may already know the name; the local session cache knows it from the previous
  // run. Both avoid a network round trip for a greeting. setState stays in the async callbacks.
  useEffect(() => {
    if (cached) return;
    let mounted = true;
    void readCachedProfileName().then((name) => {
      if (!mounted || !name) return;
      cached = { id: 'cache', name };
      setProfileName(name);
    });
    void load().then(() => { if (mounted && cached) setProfileName(cached.name); });
    return () => { mounted = false; };
  }, [activeProfileId]);

  return `${pickName(profileName, displayName)}，${timeOfDay()}`;
}

function pickName(profileName: string | null, displayName: string | null | undefined): string {
  const candidate = (profileName ?? displayName ?? '').trim();
  // A credential-shaped display name (email/@, long token) must never greet the user.
  if (!candidate || candidate.includes('@') || candidate.length > 24) return '你好';
  return candidate.split(/\s+/)[0];
}

function timeOfDay(now = new Date()): string {
  const hour = now.getHours();
  if (hour < 5) return '夜深了';
  if (hour < 11) return '早上好';
  if (hour < 13) return '中午好';
  if (hour < 18) return '下午好';
  if (hour < 23) return '晚上好';
  return '夜深了';
}
