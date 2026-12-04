import Constants from 'expo-constants';
import * as Device from 'expo-device';
import * as Notifications from 'expo-notifications';
import { AndroidImportance } from 'expo-notifications';
import * as SecureStore from 'expo-secure-store';
import { Platform } from 'react-native';
import { router } from 'expo-router';
import { registerPushToken, revokePushToken, type PushPlatform } from '../api/notificationApi';
import { hasStoredCookie } from '../auth/cookieStore';

/** Device-level push preference. Not a credential, but it lives beside the cookie and locale in
 * SecureStore instead of AsyncStorage so there is one persisted-state store in the app. */
const STORAGE_KEY = 'jc.push';

export type PushAvailability = 'available' | 'unavailable' | 'denied';

export type PushEnableResult =
  | { ok: true; token: string }
  | { ok: false; reason: 'unavailable' | 'denied' | 'error' };

export type PushDisableResult = { ok: true; warning: boolean };

type StoredPush = { enabled: boolean; token: string };

/** The EAS project id is what getExpoPushTokenAsync needs. `extra.eas` comes from app config,
 * `easConfig` from the EAS build manifest. Neither exists in Expo Go or a bare local start. */
function getProjectId(): string | null {
  const fromConfig = (Constants.expoConfig?.extra as { eas?: { projectId?: unknown } } | undefined)?.eas?.projectId;
  const fromEas = (Constants.easConfig as { projectId?: unknown } | null)?.projectId;
  const value = fromConfig ?? fromEas;
  return typeof value === 'string' && value.length > 0 ? value : null;
}

function remotePushSupported(): boolean {
  return Platform.OS !== 'web' && Device.isDevice && getProjectId() !== null;
}

function currentPlatform(): PushPlatform {
  return Platform.OS === 'ios' ? 'ios' : 'android';
}

async function readStored(): Promise<StoredPush | null> {
  try {
    const raw = await SecureStore.getItemAsync(STORAGE_KEY);
    if (!raw) return null;
    const parsed: unknown = JSON.parse(raw);
    if (!parsed || typeof parsed !== 'object') return null;
    const value = parsed as Record<string, unknown>;
    if (typeof value.enabled !== 'boolean' || typeof value.token !== 'string') return null;
    return { enabled: value.enabled, token: value.token };
  } catch {
    return null;
  }
}

async function writeStored(record: StoredPush): Promise<void> {
  try {
    await SecureStore.setItemAsync(STORAGE_KEY, JSON.stringify(record));
  } catch {
    // A failed write only costs the next launch its re-registration.
  }
}

/** Whether the user has opted in on this device. */
export async function isPushEnabled(): Promise<boolean> {
  return (await readStored())?.enabled === true;
}

/**
 * Why push can or cannot be used, without prompting for permission. `unavailable` covers web,
 * simulators, and builds with no EAS project id; `denied` means the OS has refused notifications.
 */
export async function pushAvailability(): Promise<PushAvailability> {
  if (!remotePushSupported()) return 'unavailable';
  try {
    const permissions = await Notifications.getPermissionsAsync();
    return permissions.status === 'denied' ? 'denied' : 'available';
  } catch {
    return 'unavailable';
  }
}

/**
 * Ask for permission, obtain the Expo push token, register it with the server, and remember the
 * opt-in. Returns a discriminated result so the settings screen can explain each failure instead
 * of flipping a switch that does nothing.
 */
export async function enablePush(): Promise<PushEnableResult> {
  const projectId = getProjectId();
  if (!remotePushSupported() || !projectId) return { ok: false, reason: 'unavailable' };

  try {
    let permissions = await Notifications.getPermissionsAsync();
    if (permissions.status !== 'granted') permissions = await Notifications.requestPermissionsAsync();
    if (permissions.status !== 'granted') return { ok: false, reason: 'denied' };

    if (Platform.OS === 'android') {
      await Notifications.setNotificationChannelAsync('default', {
        name: 'default',
        importance: AndroidImportance.DEFAULT,
      });
    }

    const token = await Notifications.getExpoPushTokenAsync({ projectId });
    await registerPushToken(token.data, currentPlatform());
    await writeStored({ enabled: true, token: token.data });
    return { ok: true, token: token.data };
  } catch {
    // Never log the token or the underlying error body: both can carry device identifiers.
    return { ok: false, reason: 'error' };
  }
}

/**
 * Opt out locally and release the token server-side. A failed revoke is non-fatal: the local
 * record is already gone, so the user is no longer opted in on this device, and the server's
 * token is inert once the app stops receiving it.
 */
export async function disablePush(): Promise<PushDisableResult> {
  const stored = await readStored();
  try {
    await SecureStore.deleteItemAsync(STORAGE_KEY);
  } catch {
    // Clearing below still reflects the user's intent for this session.
  }
  if (!stored?.token) return { ok: true, warning: false };
  try {
    await revokePushToken(stored.token);
    return { ok: true, warning: false };
  } catch {
    return { ok: true, warning: true };
  }
}

/**
 * Called once at launch. Only runs for a user who opted in before — it never prompts. The Expo
 * token can rotate, so it is refreshed when possible and the server is told about the current
 * one; if refreshing fails, the stored token is re-registered best-effort.
 */
export async function syncPushOnLaunch(): Promise<void> {
  const stored = await readStored();
  if (!stored?.enabled) return;
  // Registration is an authenticated call; after sign-out there is nothing to attach the token
  // to, and firing it would surface a spurious 401 that clears the session view.
  if (!(await hasStoredCookie())) return;

  const projectId = getProjectId();
  if (!projectId || !remotePushSupported()) return;

  try {
    const permissions = await Notifications.getPermissionsAsync();
    if (permissions.status !== 'granted') return;

    let token = stored.token;
    try {
      const current = await Notifications.getExpoPushTokenAsync({ projectId });
      token = current.data;
    } catch {
      // Keep the stored token; the server registration below still refreshes ownership.
    }
    await registerPushToken(token, currentPlatform());
    if (token !== stored.token) await writeStored({ enabled: true, token });
  } catch {
    // Launch sync is best-effort; the settings screen can show the real state.
  }
}

type PushGlobals = { __jcNotificationResponseListener?: boolean };

/**
 * Foreground presentation and tap routing. The response listener is guarded through globalThis
 * so a dev fast-refresh does not stack duplicate listeners that would navigate twice.
 */
export function setupPushNotifications(): void {
  if (Platform.OS === 'web') return;

  Notifications.setNotificationHandler({
    handleNotification: async () => ({
      shouldShowBanner: true,
      shouldShowList: true,
      shouldPlaySound: true,
      shouldSetBadge: false,
    }),
  });

  const globals = globalThis as PushGlobals;
  if (globals.__jcNotificationResponseListener) return;
  globals.__jcNotificationResponseListener = true;

  Notifications.addNotificationResponseReceivedListener((response) => {
    const data = response.notification.request.content.data as Record<string, unknown> | undefined;
    const sessionId = data?.mock_session_id;
    if (data?.type === 'mock_report_ready' && typeof sessionId === 'string' && sessionId) {
      router.push({ pathname: '/report/[sessionId]', params: { sessionId } });
    }
  });
}
