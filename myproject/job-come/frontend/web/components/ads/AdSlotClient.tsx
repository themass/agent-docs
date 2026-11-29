"use client";

import { useEffect, useRef, useState } from "react";

import { getAdsConsent, type AdsConsent } from "@/lib/consent";

/**
 * The push that turns a bare `<ins>` into a filled ad slot.
 *
 * `adsbygoogle` is loaded once per document by AdScript; each unit just declares
 * itself and pushes. The push is guarded to run once because React StrictMode
 * mounts effects twice in development and a double push asks Google for two ads
 * in one slot.
 */
export function AdSlotClient({
  slot,
  format = "auto",
  layoutKey,
  minHeight = "90px",
}: {
  slot: string;
  format?: "auto" | "fluid";
  /** Only the fluid (in-feed) format carries one; it pins the matched layout. */
  layoutKey?: string;
  minHeight?: string;
}) {
  const pushed = useRef(false);
  const [consent, setConsent] = useState<AdsConsent | null | undefined>(undefined);

  // Read once, then follow the banner: a choice made without reloading must open
  // (or close) the slots on the page that are already mounted.
  useEffect(() => {
    setConsent(getAdsConsent());
    const sync = () => setConsent(getAdsConsent());
    window.addEventListener("jc-ads-consent", sync);
    return () => window.removeEventListener("jc-ads-consent", sync);
  }, []);

  useEffect(() => {
    if (consent !== "granted" || pushed.current) return;
    pushed.current = true;
    const w = window as unknown as { adsbygoogle?: unknown[] };
    (w.adsbygoogle = w.adsbygoogle || []).push({});
  }, [consent]);

  // Undecided or denied: no unit in the DOM at all, so no ad cookie is ever set
  // against a user who did not agree.
  if (consent !== "granted") return null;

  return (
    <ins
      className="adsbygoogle block w-full"
      style={{ display: "block", minHeight }}
      data-ad-slot={slot}
      data-ad-format={format}
      {...(layoutKey ? { "data-ad-layout-key": layoutKey } : {})}
      {...(format === "auto" ? { "data-full-width-responsive": "true" } : {})}
    />
  );
}
