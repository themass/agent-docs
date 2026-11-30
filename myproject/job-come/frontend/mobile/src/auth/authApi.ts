import { apiRequest } from '../api/client';

export type UserContext = {
  id: string; email: string; email_verified: boolean; role: 'user' | 'admin'; display_name: string | null;
};
export type AuthContext = {
  actor: string; user: UserContext | null; active_profile_id: string | null; merge_conflict?: unknown | null;
};
type AuthSuccess = { user: UserContext; active_profile_id: string | null; merge_conflict: unknown | null };

export function restoreAuth(): Promise<AuthContext> { return apiRequest<AuthContext>('/auth/context'); }
export function login(email: string, password: string): Promise<AuthSuccess> {
  return apiRequest<AuthSuccess>('/auth/login', { method: 'POST', body: JSON.stringify({ email, password }) });
}
export async function logout(): Promise<void> { await apiRequest<void>('/auth/logout', { method: 'POST' }); }
