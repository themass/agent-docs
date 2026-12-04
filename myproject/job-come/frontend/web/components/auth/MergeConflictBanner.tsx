"use client";

import { useLocale, useTranslations } from "next-intl";

import { userFacingApiError } from "@/lib/api/user-error";

import { useState } from "react";

import { resolveMerge } from "@/lib/api/auth";
import { useAuth } from "@/lib/auth/AuthProvider";

type MergeConflict = {
  guest_profile: { id: string; contact_name: string | null; updated_at: string };
  account_profile: { id: string; contact_name: string | null; updated_at: string };
};

export function MergeConflictBanner() {
  const { context, refresh } = useAuth();
  const t = useTranslations("workbench.agent.mergeConflict");
  const locale = useLocale();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const conflict = context?.merge_conflict as MergeConflict | null | undefined;
  if (!conflict) return null;

  async function choose(choice: "keep_guest" | "keep_account") {
    setBusy(true);
    setError(null);
    try {
      await resolveMerge(choice);
      await refresh();
    } catch (err) {
      setError(userFacingApiError(err, t("mergeError"), locale));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="rounded-xl bg-warn-50 p-4 text-sm ring-1 ring-inset ring-warn-200">
      <p className="font-medium text-warn-900">{t("detected")}</p>
      <ul className="mt-2 space-y-1 text-warn-900">
        <li>{t("guest", { name: conflict.guest_profile.contact_name ?? conflict.guest_profile.id })}</li>
        <li>{t("account", { name: conflict.account_profile.contact_name ?? conflict.account_profile.id })}</li>
      </ul>
      <div className="mt-3 flex flex-wrap gap-2">
        <button
          type="button"
          disabled={busy}
          onClick={() => void choose("keep_guest")}
          className="btn btn-md bg-warn-700 text-white shadow-xs hover:bg-warn-900"
        >
          {t("keepGuest")}
        </button>
        <button
          type="button"
          disabled={busy}
          onClick={() => void choose("keep_account")}
          className="btn btn-md bg-surface text-warn-900 shadow-xs ring-1 ring-inset ring-warn-200 hover:bg-warn-100"
        >
          {t("keepAccount")}
        </button>
      </div>
      {error ? <p className="mt-2 text-danger-700" role="alert">
          {error}
        </p> : null}
    </div>
  );
}
