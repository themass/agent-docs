import { zh } from './messages/zh';

export const LOCALES = ['zh', 'en'] as const;
export type Locale = (typeof LOCALES)[number];
export const DEFAULT_LOCALE: Locale = 'zh';

/** The shape every catalog must satisfy; en.ts is annotated with it so keys must match. */
export type Messages = typeof zh;

type Leaves<T> = {
  [K in keyof T & string]: T[K] extends string ? K : `${K}.${Leaves<T[K]>}`;
}[keyof T & string];

/** Every dotted message key, e.g. "profile.title". */
export type MessageKey = Leaves<Messages>;
