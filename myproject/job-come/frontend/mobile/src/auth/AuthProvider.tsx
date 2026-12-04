import React, { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react';
import { clearCookies, hasStoredCookie } from './cookieStore';
import { onUnauthorized } from '../api/client';
import { clearCachedSession, readCachedSession, writeCachedSession } from './sessionCache';
import { login as loginRequest, logout as logoutRequest, restoreAuth, type UserContext } from './authApi';

type AuthValue = {
  status: 'loading' | 'signedOut' | 'signedIn'; user: UserContext | null; activeProfileId: string | null;
  login: (email: string, password: string) => Promise<void>; logout: () => Promise<void>;
  /** Drop the local session without calling the server (used after the account itself is deleted). */
  clearSession: () => Promise<void>;
  setActiveProfileId: (id: string | null) => void;
};
const AuthContext = createContext<AuthValue | null>(null);

export function AuthProvider({ children }: React.PropsWithChildren) {
  const [status, setStatus] = useState<AuthValue['status']>('loading');
  const [user, setUser] = useState<UserContext | null>(null);
  const [activeProfileId, setActiveProfileId] = useState<string | null>(null);

  // A cold start shows the app from the last known display state while the session is verified
  // in the background. /auth/context takes seconds on this network, and gating the UI on it put
  // a spinner in front of an app the server had already authorised. Nothing secret is cached:
  // the cookie lives in cookieStore, every request is still authenticated, and a 401 clears both.
  useEffect(() => {
    let mounted = true;
    void (async () => {
      const [cookie, cached] = await Promise.all([hasStoredCookie(), readCachedSession()]);
      if (!mounted) return;
      if (cached) {
        setUser({ id: cached.userId, email: cached.email, email_verified: true, role: 'user', display_name: cached.displayName });
        setActiveProfileId(cached.activeProfileId);
        setStatus('signedIn');
      } else if (!cookie) {
        setStatus('signedOut');
      }
    })();
    return () => { mounted = false; };
  }, []);

  // A 401 from any request means the cookie is gone: drop the cached view too, or the app keeps
  // greeting a user whose session just died.
  useEffect(() => onUnauthorized(() => {
    void clearCachedSession();
    setUser(null); setActiveProfileId(null); setStatus('signedOut');
  }), []);

  // Reconcile with the server after the optimistic view; the truth wins either way.
  useEffect(() => {
    let mounted = true;
    restoreAuth().then(async (context) => {
      if (!mounted) return;
      setUser(context.user);
      setActiveProfileId(context.active_profile_id);
      const signedIn = context.actor === 'user' && !!context.user;
      setStatus(signedIn ? 'signedIn' : 'signedOut');
      if (signedIn && context.user) {
        await writeCachedSession({
          userId: context.user.id, email: context.user.email,
          displayName: context.user.display_name, activeProfileId: context.active_profile_id,
          profileName: null,
        });
      } else await clearCachedSession();
    }).catch(async () => {
      await clearCookies();
      await clearCachedSession();
      if (mounted) { setUser(null); setActiveProfileId(null); setStatus('signedOut'); }
    });
    return () => { mounted = false; };
  }, []);

  const login = useCallback(async (email: string, password: string) => {
    const result = await loginRequest(email, password);
    setUser(result.user);
    setActiveProfileId(result.active_profile_id);
    setStatus('signedIn');
    await writeCachedSession({
      userId: result.user.id, email: result.user.email,
      displayName: result.user.display_name, activeProfileId: result.active_profile_id,
      profileName: null,
    });
  }, []);
  const logout = useCallback(async () => {
    try { await logoutRequest(); }
    finally {
      await clearCookies(); await clearCachedSession();
      setUser(null); setActiveProfileId(null); setStatus('signedOut');
    }
  }, []);
  // After DELETE /auth/account the cookie is already dead server-side, so a logout request would
  // only 401; clear the same local state directly.
  const clearSession = useCallback(async () => {
    await clearCookies(); await clearCachedSession();
    setUser(null); setActiveProfileId(null); setStatus('signedOut');
  }, []);
  const value = useMemo(() => ({ status, user, activeProfileId, login, logout, clearSession, setActiveProfileId }),
    [status, user, activeProfileId, login, logout, clearSession]);
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}
export function useAuth(): AuthValue {
  const value = useContext(AuthContext);
  if (!value) throw new Error('useAuth must be used inside AuthProvider.');
  return value;
}
