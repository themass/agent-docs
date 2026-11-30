import * as SecureStore from 'expo-secure-store';

const STORAGE_KEY_PREFIX = 'jc.native.mock-session.v1.';
const storageKey = (profileId: string) => `${STORAGE_KEY_PREFIX}${profileId}`;

export type StoredMockSession = {
  profileId: string;
  sessionId: string;
  questionIndex: number;
  lastAnswerSaved: boolean;
};

export async function readStoredMockSession(profileId: string): Promise<StoredMockSession | null> {
  const key = storageKey(profileId);
  const value = await SecureStore.getItemAsync(key);
  if (!value) return null;
  try {
    const parsed: unknown = JSON.parse(value);
    if (!parsed || typeof parsed !== 'object') throw new Error('Invalid stored session');
    const record = parsed as Record<string, unknown>;
    if (
      record.profileId !== profileId || typeof record.sessionId !== 'string'
      || typeof record.questionIndex !== 'number' || typeof record.lastAnswerSaved !== 'boolean'
    ) throw new Error('Invalid stored session');
    return {
      profileId: record.profileId,
      sessionId: record.sessionId,
      questionIndex: Math.max(0, Math.floor(record.questionIndex)),
      lastAnswerSaved: record.lastAnswerSaved,
    };
  } catch {
    await SecureStore.deleteItemAsync(key);
    return null;
  }
}

export function saveStoredMockSession(session: StoredMockSession): Promise<void> {
  return SecureStore.setItemAsync(storageKey(session.profileId), JSON.stringify(session));
}

export function clearStoredMockSession(profileId: string): Promise<void> {
  return SecureStore.deleteItemAsync(storageKey(profileId));
}
