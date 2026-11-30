import React, { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react';
import { clearCookies } from './cookieStore';
import { login as loginRequest, logout as logoutRequest, restoreAuth, type UserContext } from './authApi';

type AuthValue = {
  status: 'loading' | 'signedOut' | 'signedIn'; user: UserContext | null; activeProfileId: string | null;
  login: (email: string, password: string) => Promise<void>; logout: () => Promise<void>;
  setActiveProfileId: (id: string | null) => void;
};
const AuthContext = createContext<AuthValue | null>(null);

export function AuthProvider({ children }: React.PropsWithChildren) {
  const [status, setStatus] = useState<AuthValue['status']>('loading');
  const [user, setUser] = useState<UserContext | null>(null);
  const [activeProfileId, setActiveProfileId] = useState<string | null>(null);
  useEffect(() => {
    let mounted = true;
    restoreAuth().then((context) => {
      if (!mounted) return;
      setUser(context.user);
      setActiveProfileId(context.active_profile_id);
      setStatus(context.actor === 'user' && context.user ? 'signedIn' : 'signedOut');
    }).catch(async () => {
      await clearCookies();
      if (mounted) setStatus('signedOut');
    });
    return () => { mounted = false; };
  }, []);

  const login = useCallback(async (email: string, password: string) => {
    const result = await loginRequest(email, password);
    setUser(result.user);
    setActiveProfileId(result.active_profile_id);
    setStatus('signedIn');
  }, []);
  const logout = useCallback(async () => {
    try { await logoutRequest(); }
    finally {
      await clearCookies(); setUser(null); setActiveProfileId(null); setStatus('signedOut');
    }
  }, []);
  const value = useMemo(() => ({ status, user, activeProfileId, login, logout, setActiveProfileId }),
    [status, user, activeProfileId, login, logout]);
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}
export function useAuth(): AuthValue {
  const value = useContext(AuthContext);
  if (!value) throw new Error('useAuth must be used inside AuthProvider.');
  return value;
}
