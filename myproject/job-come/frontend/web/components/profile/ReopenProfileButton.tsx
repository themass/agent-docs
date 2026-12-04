"use client";

import { useTranslations } from "next-intl";
import { userFacingApiError } from "@/lib/api/user-error";

import { useState } from "react";

import { reopenProfile, type Profile } from "@/lib/api/profile";

type Props = {
  profile: Profile;
  onReopened: (profile: Profile) => void;
};

export function ReopenProfileButton({ profile, onReopened }: Props) {
  const t = useTranslations("workbench.profile.reopen");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  if (profile.status !== "confirmed") return null;

  return (
    <div className="flex items-center gap-2">
      <button
        type="button"
        disabled={busy}
        onClick={async () => {
          setBusy(true);
          setError(null);
          try {
            const next = await reopenProfile(profile.id);
            onReopened(next);
          } catch (err) {
            setError(userFacingApiError(err, t("failed")));
          } finally {
            setBusy(false);
          }
        }}
        className="btn btn-sm btn-secondary shrink-0"
        title={t("title")}
      >
        {busy ? t("working") : (
          <>
            <span className="sm:hidden">{t("buttonShort")}</span>
            <span className="hidden sm:inline">{t("buttonLong")}</span>
          </>
        )}
      </button>
      {error ? <span className="text-xs text-danger-600">{error}</span> : null}
    </div>
  );
}
