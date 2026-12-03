import { hasLocale } from "next-intl";
import { getRequestConfig } from "next-intl/server";

import { routing } from "./routing";

/**
 * Server-side message loading. Messages live in `messages/<locale>.json`.
 *
 * The fallback to `defaultLocale` is deliberate: without it a stale or forged
 * `x-next-intl-locale` value would crash the page on a missing import.
 */
export default getRequestConfig(async ({ requestLocale }) => {
  const requested = await requestLocale;
  const locale = hasLocale(routing.locales, requested) ? requested : routing.defaultLocale;
  return {
    locale,
    messages: (await import(`../messages/${locale}.json`)).default,
  };
});
