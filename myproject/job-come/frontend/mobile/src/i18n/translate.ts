import { en } from './messages/en';
import { zh } from './messages/zh';
import { DEFAULT_LOCALE, type Locale, type MessageKey } from './types';

const MESSAGES: Record<Locale, typeof zh> = { zh, en };

let activeLocale: Locale = DEFAULT_LOCALE;

export type TranslationParams = Record<string, string | number>;

/** Locale currently in memory; set by I18nProvider so non-React modules can translate too. */
export function getLocale(): Locale {
  return activeLocale;
}

export function setActiveLocale(locale: Locale): void {
  activeLocale = locale;
}

/**
 * Look up a dotted message key and interpolate `{name}` params. Falls back to the key itself if
 * the key is missing (a bug, not a user-facing string) and leaves unknown placeholders intact.
 */
export function translate(key: MessageKey, params?: TranslationParams, locale: Locale = activeLocale): string {
  const value = key.split('.').reduce<unknown>(
    (node, part) => (node && typeof node === 'object' ? (node as Record<string, unknown>)[part] : undefined),
    MESSAGES[locale],
  );
  if (typeof value !== 'string') return key;
  if (!params) return value;
  return value.replace(/\{(\w+)\}/g, (match, name: string) => (name in params ? String(params[name]) : match));
}

/** Shorthand used by non-component modules (API errors, helpers). */
export const t = translate;
