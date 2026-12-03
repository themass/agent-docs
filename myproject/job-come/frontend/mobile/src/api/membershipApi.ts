import { apiRequest } from './client';

/** Mirrors MembershipResponse on the server (schemas/membership.py).
 *
 * Read this before offering a download: a free account gets one download for the lifetime of
 * the account. Every preview path (elevate preview, its stream, a version's HTML) is free and
 * must never call export — the export is what claims and consumes the quota. */
export type Membership = {
  tier: 'free' | 'vip' | 'admin';
  vip_expires_at: string | null;
  unlimited_download: boolean;
  free_download_available: boolean;
  free_download_used_at: string | null;
  monthly_price_cny: number;
  monthly_days: number;
  purchase_url: string | null;
};

export function getMembership(): Promise<Membership> {
  return apiRequest<Membership>('/membership/me');
}
