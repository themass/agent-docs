import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from 'react';
import { readStoredLocale, writeStoredLocale } from './storage';
import { DEFAULT_LOCALE, type Locale, type MessageKey } from './types';
import { setActiveLocale, translate, type TranslationParams } from './translate';

type I18nContextValue = {
  locale: Locale;
  setLocale: (locale: Locale) => void;
};

const I18nContext = createContext<I18nContextValue | null>(null);

/**
 * Holds the user's UI language. The default is zh until the stored preference arrives; the
 * module-level active locale is updated in lockstep so API/helper modules translate too.
 */
export function I18nProvider({ children }: { children: ReactNode }) {
  const [locale, setLocaleState] = useState<Locale>(DEFAULT_LOCALE);

  useEffect(() => {
    let mounted = true;
    void readStoredLocale().then((stored) => {
      if (!mounted || !stored) return;
      setActiveLocale(stored);
      setLocaleState(stored);
    });
    return () => { mounted = false; };
  }, []);

  const setLocale = useCallback((next: Locale) => {
    setActiveLocale(next);
    setLocaleState(next);
    void writeStoredLocale(next);
  }, []);

  const value = useMemo<I18nContextValue>(() => ({ locale, setLocale }), [locale, setLocale]);

  return <I18nContext.Provider value={value}>{children}</I18nContext.Provider>;
}

export type Translate = (key: MessageKey, params?: TranslationParams) => string;

export function useI18n(): { locale: Locale; setLocale: (locale: Locale) => void; t: Translate } {
  const value = useContext(I18nContext);
  if (!value) throw new Error('useI18n must be used inside I18nProvider');
  const { locale, setLocale } = value;
  // `locale` is passed explicitly so a locale change re-creates t and re-renders every caller.
  const t = useCallback<Translate>((key, params) => translate(key, params, locale), [locale]);
  return { locale, setLocale, t };
}
