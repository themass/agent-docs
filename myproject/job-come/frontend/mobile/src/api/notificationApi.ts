import { apiRequest } from './client';

export type PushPlatform = 'android' | 'ios';

/** Register (or re-own) this device's Expo push token. The server treats the token as the key,
 * so re-registering the same token updates which account owns it. */
export function registerPushToken(token: string, platform: PushPlatform): Promise<void> {
  return apiRequest<void>('/notifications/push-tokens', {
    method: 'POST',
    body: JSON.stringify({ token, platform }),
  });
}

/** Release this device's token so the account stops receiving its notifications. */
export function revokePushToken(token: string): Promise<void> {
  return apiRequest<void>(`/notifications/push-tokens/${encodeURIComponent(token)}`, {
    method: 'DELETE',
  });
}
