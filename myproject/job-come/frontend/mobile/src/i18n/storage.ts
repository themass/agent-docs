import * as SecureStore from 'expo-secure-store';
import { LOCALES, type Locale } from './types';

/** UI preference, not a credential; SecureStore is already the app's persisted-state store. */
export const LOCALE_STORAGE_KEY = 'jc.ui.locale';

function isLocale(value: string | null): value is Locale {
  return value !== null && (LOCALES as readonly string[]).includes(value);
}

export async function readStoredLocale(): Promise<Locale | null> {
  try {
    const stored = await SecureStore.getItemAsync(LOCALE_STORAGE_KEY);
    return isLocale(stored) ? stored : null;
  } catch {
    return null;
  }
}

export async function writeStoredLocale(locale: Locale): Promise<void> {
  try {
    await SecureStore.setItemAsync(LOCALE_STORAGE_KEY, locale);
  } catch {
    // A failed preference write must not break language switching for this session.
  }
}
