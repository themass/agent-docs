import { ADSENSE_CLIENT } from "@/lib/legal";

/**
 * The AdSense base tag, once per document, only when a publisher id is set.
 *
 * The `client=` parameter carries the publisher id, so the per-unit `<ins>` in
 * AdSlotClient never repeats it. Rendered in the body like AnalyticsScript —
 * Google accepts it anywhere; `async` means it never blocks paint.
 */
export function AdScript() {
  if (!ADSENSE_CLIENT) return null;
  return (
    <script
      async
      src={`https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=${ADSENSE_CLIENT}`}
      crossOrigin="anonymous"
    />
  );
}
