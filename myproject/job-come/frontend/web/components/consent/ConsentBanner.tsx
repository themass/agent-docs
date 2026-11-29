"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";

import { adSurfaceAt } from "@/lib/ads/slots";
import { getAdsConsent, setAdsConsent, type AdsConsent } from "@/lib/consent";
import { ADSENSE_CLIENT } from "@/lib/legal";

/**
 * Asks before any advertising cookie is set. Mounted only when an ad client id is configured,
 * so the page never claims to show ads that are not running.
 */
export function ConsentBanner() {
  const [consent, setConsent] = useState<AdsConsent | null | undefined>(undefined);
  const pathname = usePathname();

  useEffect(() => {
    setConsent(getAdsConsent());
  }, []);

  // Same whitelist as the slots: a page that can never show an ad never asks for
  // consent to one. (A 404 is not in the whitelist, so unknown URLs do not get the
  // notice either — the 404's slot only fills for visitors who already decided.)
  if (!ADSENSE_CLIENT || consent !== null || adSurfaceAt(pathname) === null) return null;

  function decide(value: AdsConsent) {
    setAdsConsent(value);
    setConsent(value);
    // Slots already mounted on the page follow the choice without a reload.
    window.dispatchEvent(new Event("jc-ads-consent"));
  }

  return (
    <div
      role="dialog"
      aria-label="广告与 Cookie 同意"
      className="fixed inset-x-3 bottom-3 z-[9000] mx-auto flex max-w-3xl flex-col gap-3 rounded-xl border border-surface-border bg-surface p-4 shadow-card sm:flex-row sm:items-center"
    >
      <p className="flex-1 text-xs leading-relaxed text-ink-600">
        我们在部分公开页面使用 Google AdSense 广告，它会使用 Cookie。选择“不同意”后，页面上不会出现广告；同意后才会加载。
        详见 <Link href="/privacy" className="underline">隐私政策</Link>。
      </p>
      <div className="flex shrink-0 gap-2">
        <button type="button" onClick={() => decide("denied")} className="btn btn-sm btn-ghost">
          不同意
        </button>
        <button type="button" onClick={() => decide("granted")} className="btn btn-sm btn-primary">
          同意
        </button>
      </div>
    </div>
  );
}
