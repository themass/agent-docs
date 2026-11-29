"use client";

import { useEffect, useState } from "react";

import { getAdsConsent } from "@/lib/consent";
import { ADSENSE_CLIENT } from "@/lib/legal";

/**
 * The AdSense base tag, once per document, only with a publisher id configured
 * AND consent granted.
 *
 * The tag itself can set cookies, so gating the `<ins>` push is not enough: a page
 * that carries a slot (the 404 has one, and no banner by design) must still fetch
 * nothing from Google before the visitor decided. Once decided, mounting this
 * client component re-renders and the tag arrives; AdSlotClient re-reads consent on
 * the same event and pushes.
 *
 * The `client=` parameter carries the publisher id, so the per-unit `<ins>` in
 * AdSlotClient never repeats it. `async` means it never blocks paint.
 */
export function AdScript() {
  const [granted, setGranted] = useState<boolean | null>(null);

  useEffect(() => {
    const sync = () => setGranted(getAdsConsent() === "granted");
    sync();
    window.addEventListener("jc-ads-consent", sync);
    return () => window.removeEventListener("jc-ads-consent", sync);
  }, []);

  if (!ADSENSE_CLIENT || granted !== true) return null;
  return (
    <script
      async
      src={`https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=${ADSENSE_CLIENT}`}
      crossOrigin="anonymous"
    />
  );
}
