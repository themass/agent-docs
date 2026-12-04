"use client";

import { useTranslations } from "next-intl";

import type { RequirementEvidence } from "@/lib/api/jobs";

export function RequirementEvidenceList({ items, profileVersion }: {
  items: RequirementEvidence[];
  profileVersion?: number | null;
}) {
  const t = useTranslations("workbench.jobs");
  if (items.length === 0) return null;
  return (
    <div className="space-y-2">
      <h3 className="text-sm font-semibold text-ink-900">{t("requirementsTitle")}</h3>
      <p className="text-xs leading-relaxed text-ink-500">
        {profileVersion
          ? t("evidenceVersionKnown", { version: profileVersion })
          : t("evidenceVersionUnknown")}
        {t("evidenceDisclaimer")}
      </p>
      {items.map((item, index) => (
        <details key={`${item.requirement}-${index}`} className="card-sunken px-3 py-3">
          <summary className="cursor-pointer text-sm text-ink-900 focus-visible:outline focus-visible:outline-2 focus-visible:outline-brand-500">
            <span className="mr-2">{item.requirement}</span>
            <span className={item.status === "supported" ? "badge badge-neutral" : "badge badge-warn"}>
              {t(`status.${item.status}`)}
            </span>
          </summary>
          <div className="mt-3 space-y-2 text-sm leading-relaxed text-ink-700">
            <p className="text-xs text-ink-500">
              {t(`importance.${item.importance}`)} · {t(`basis.${item.importance_basis}`)}
            </p>
            {item.evidence.map((citation, i) => (
              <blockquote key={i} className="whitespace-pre-wrap break-words border-l-2 border-surface-border pl-3">
                {citation.quote}
              </blockquote>
            ))}
            {item.next_question ? <p>{item.next_question}</p> : null}
          </div>
        </details>
      ))}
    </div>
  );
}
