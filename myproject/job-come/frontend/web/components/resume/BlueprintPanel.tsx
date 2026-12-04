"use client";

import { useTranslations } from "next-intl";
import { useState } from "react";

import type { ResumeBlueprintReport, ResumeStructure } from "@/lib/api/resume";

type Props = {
  blueprint?: ResumeBlueprintReport | null;
  structure?: ResumeStructure | null;
  /** Jump to the evidence questions, which is how most unmet requirements get fixed. */
  onGoToEvidence?: () => void;
  /** Open the per-bullet change list, where the moves below can be read in context. */
  onGoToChanges?: () => void;
};

const SECTION_KEYS = new Set([
  "summary",
  "experience",
  "experience_blocks",
  "projects",
  "project_blocks",
  "skills",
  "skills_block",
  "education",
  "education_blocks",
  "certifications",
  "publications",
]);

type Translator = (key: string, values?: Record<string, string | number>) => string;

function sectionLabel(key: string, t: Translator): string {
  return SECTION_KEYS.has(key) ? t(`sections.${key}`) : key;
}

/**
 * The document-level report: what bar this resume is being written to, and which parts
 * of it the current draft clears.
 *
 * Why this panel exists
 * ---------------------
 * Two complaints have the same root cause. "不同岗位有不同的方法论" was true in the code
 * and invisible in the product — the role family only ever reached the writer prompt.
 * And "只是逐条优化文字，没有根本性提升" was partly a perception problem: the draft had
 * already been re-ordered and re-sectioned, but every signal on screen was sentence-level,
 * so that work read as polish.
 *
 * So this shows the two things a per-bullet diff structurally cannot: the *contract*
 * (what a resume in this family must do) and the *document moves* (what changed above
 * the sentence). Each unmet requirement states what is wrong, why it costs the user a
 * screen, and the one action that fixes it.
 *
 * Everything here is measured by deterministic checks, never by a model, and nothing
 * here blocks export. A structural shortfall that the user chooses to accept is their
 * call; a checklist that refuses to let them download is a product that does not ship.
 */
export function BlueprintPanel({
  blueprint,
  structure,
  onGoToEvidence,
  onGoToChanges,
}: Props) {
  const t = useTranslations("workbench.resume.blueprint");
  // Collapsed by default: step 3 already carries the controls, the evidence prompts and
  // the document itself, and pushing the resume below the fold is the exact complaint
  // this panel is meant to answer.
  const [expanded, setExpanded] = useState(false);

  if (!blueprint) return null;

  const { blueprint: bp, findings, met, total } = blueprint;
  const unmet = findings.filter((f) => !f.met);
  const allMet = total > 0 && met === total;
  const moves = structure?.moves ?? [];
  const reordered = Boolean(structure?.section_order_changed);

  const unmetSummary = allMet
    ? t("allMet")
    : unmet.length === 1
      ? t("unmetOne", { label: unmet[0].label })
      : t("unmetMany", {
          count: unmet.length,
          labels: `${unmet
            .slice(0, 2)
            .map((f) => f.label)
            .join(t("listSeparator"))}${unmet.length > 2 ? t("unmetMore") : ""}`,
        });

  const collapsedSummary =
    reordered && moves.length
      ? t("collapsedBoth", { count: moves.length })
      : reordered
        ? t("collapsedReordered")
        : moves.length
          ? t("collapsedMoves", { count: moves.length })
          : "";

  return (
    <section className="card card-pad">
      <button
        type="button"
        onClick={() => setExpanded((v) => !v)}
        aria-expanded={expanded}
        className="flex w-full items-start justify-between gap-3 text-left"
      >
        <div className="min-w-0">
          <h3 className="flex flex-wrap items-center gap-2 text-sm font-semibold text-ink-900">
            {t("header", { label: bp.label })}
            <span className={`badge ${allMet ? "badge-success" : "badge-warn"}`}>
              {t("metCount", { met, total })}
            </span>
          </h3>
          <p className="mt-1 max-w-prose text-xs leading-relaxed text-ink-500">
            {unmetSummary}
          </p>
        </div>
        <svg
          viewBox="0 0 20 20"
          aria-hidden="true"
          fill="currentColor"
          className={`mt-0.5 h-4 w-4 shrink-0 text-ink-500 transition-transform ${
            expanded ? "rotate-180" : ""
          }`}
        >
          <path d="M5.5 7.5 10 12l4.5-4.5H5.5Z" />
        </svg>
      </button>

      {/* A one-line summary of the document moves stays visible when collapsed: it is
          the shortest possible answer to "这次到底改了什么结构". */}
      {!expanded && (reordered || moves.length > 0) ? (
        <p className="mt-2.5 border-t border-surface-border pt-2.5 text-xs leading-relaxed text-ink-600">
          {collapsedSummary}
        </p>
      ) : null}

      {expanded ? (
        <div className="mt-4 space-y-4 border-t border-surface-border pt-4">
          {/* 1. The contract. Shown first because it is what the user asked to see:
                 the methodology for their specific role, in their own words. */}
          <div className="card-sunken p-3">
            <p className="label-meta">{t("contractTitle")}</p>
            <dl className="mt-2.5 space-y-2 text-xs leading-relaxed">
              <div>
                <dt className="font-medium text-ink-800">{t("sectionOrder")}</dt>
                <dd className="mt-0.5 text-ink-600">
                  {bp.section_order.map((s) => sectionLabel(s, t)).join(" › ")}
                </dd>
              </div>
              <div>
                <dt className="font-medium text-ink-800">{t("summaryFormula")}</dt>
                <dd className="mt-0.5 text-ink-600">{bp.summary_formula.join(" → ")}</dd>
              </div>
              <div>
                <dt className="font-medium text-ink-800">{t("scopeDimensions")}</dt>
                <dd className="mt-0.5 text-ink-600">
                  {bp.scope_dimensions.join(t("listSeparator"))}
                </dd>
              </div>
              <div>
                <dt className="font-medium text-ink-800">{t("evidenceLadder")}</dt>
                <dd className="mt-0.5 text-ink-600">{bp.evidence_ladder.join(" > ")}</dd>
              </div>
              <div>
                <dt className="font-medium text-ink-800">{t("weightRules")}</dt>
                <dd className="mt-0.5 text-ink-600">
                  {t("weightRule", {
                    lead: bp.lead_bullets,
                    tail: bp.tail_bullets,
                    percent: Math.round(bp.outcome_ratio * 100),
                    optional: bp.quantification_optional ? t("quantificationOptional") : "",
                  })}
                </dd>
              </div>
              {bp.must_haves.length ? (
                <div>
                  <dt className="font-medium text-ink-800">{t("mustHaves")}</dt>
                  <dd className="mt-0.5 text-ink-600">
                    {bp.must_haves.join(t("listSeparator"))}
                  </dd>
                </div>
              ) : null}
            </dl>
            {bp.anti_patterns.length ? (
              <div className="mt-3 border-t border-surface-border pt-2.5">
                <p className="label-meta">{t("antiPatternsTitle")}</p>
                <ul className="mt-1.5 space-y-1 text-xs leading-relaxed text-ink-600">
                  {bp.anti_patterns.map((a) => (
                    <li key={a} className="flex gap-1.5">
                      <span aria-hidden="true" className="text-ink-500">
                        ·
                      </span>
                      <span>{a}</span>
                    </li>
                  ))}
                </ul>
              </div>
            ) : null}
          </div>

          {/* 2. Per-requirement verdict. Unmet first — a checklist read top to bottom
                 should start with what needs doing. */}
          <div>
            <p className="label-meta">{t("checksTitle")}</p>
            <ul className="mt-2 space-y-2">
              {[...findings].sort((a, b) => Number(a.met) - Number(b.met)).map((f) => (
                <li
                  key={f.id}
                  className={`rounded-xl border p-3 ${
                    f.met
                      ? "border-surface-border bg-surface"
                      : "border-warn-200 bg-warn-50"
                  }`}
                >
                  <div className="flex items-start gap-2">
                    {f.met ? (
                      <svg
                        viewBox="0 0 20 20"
                        aria-hidden="true"
                        fill="currentColor"
                        className="mt-0.5 h-4 w-4 shrink-0 text-success-600"
                      >
                        <path d="M8.2 13.4 5 10.2l1.1-1.1 2.1 2.1 5.6-5.6L15 6.7l-6.8 6.7Z" />
                      </svg>
                    ) : (
                      <svg
                        viewBox="0 0 20 20"
                        aria-hidden="true"
                        fill="currentColor"
                        className="mt-0.5 h-4 w-4 shrink-0 text-warn-700"
                      >
                        <path d="M10 2.5 18.5 17H1.5L10 2.5Zm-.9 5.2v4h1.8v-4H9.1Zm0 5.3v1.8h1.8V13H9.1Z" />
                      </svg>
                    )}
                    <div className="min-w-0 flex-1">
                      <p
                        className={`text-xs font-medium ${
                          f.met ? "text-ink-800" : "text-warn-900"
                        }`}
                      >
                        {f.label}
                        <span className="ml-1.5 font-normal opacity-80">{f.detail}</span>
                      </p>
                      {!f.met ? (
                        <>
                          <p className="mt-1 text-xs leading-relaxed text-warn-900 opacity-90">
                            {f.why}
                          </p>
                          <p className="mt-1 text-xs leading-relaxed text-ink-600">
                            {t("howToFix", { fix: f.fix })}
                          </p>
                        </>
                      ) : null}
                    </div>
                  </div>
                </li>
              ))}
            </ul>
            {unmet.length && onGoToEvidence ? (
              <button
                type="button"
                onClick={onGoToEvidence}
                className="btn btn-sm btn-secondary mt-2.5"
              >
                {t("goToEvidence")}
              </button>
            ) : null}
          </div>

          {/* 3. The document moves. The per-bullet diff cannot show these, which is
                 why the structural work read as "only wording changed". */}
          {structure ? (
            <div>
              <div className="flex flex-wrap items-baseline justify-between gap-2">
                <p className="label-meta">{t("movesTitle")}</p>
                {moves.length && onGoToChanges ? (
                  <button
                    type="button"
                    onClick={onGoToChanges}
                    className="btn btn-sm btn-ghost text-brand-700 hover:text-brand-800"
                  >
                    {t("viewChanges")}
                  </button>
                ) : null}
              </div>
              <ul className="mt-2 space-y-1.5 text-xs leading-relaxed text-ink-600">
                <li>
                  {t("orderLine", {
                    order: structure.section_order.map((s) => sectionLabel(s, t)).join(" › "),
                  })}
                  {structure.section_order_reason ? (
                    <span className="text-ink-500">
                      {t("reasonParen", { reason: structure.section_order_reason })}
                    </span>
                  ) : (
                    <span className="text-ink-500">{t("defaultOrder")}</span>
                  )}
                </li>
                <li>
                  {t("scopeCoverage", {
                    covered: structure.scope_lines,
                    total: structure.blocks_total,
                  })}
                  {structure.blocks_total && structure.scope_lines < structure.blocks_total ? (
                    <span className="text-ink-500">{t("scopeMissing")}</span>
                  ) : null}
                </li>
                {structure.summary_shape ? (
                  <li>
                    {t("summaryLabel")}
                    {structure.summary_shape.conclusion_first
                      ? t("conclusionFirst")
                      : [
                          structure.summary_shape.positioning ? null : t("missingPositioning"),
                          structure.summary_shape.evidence ? null : t("missingEvidence"),
                          structure.summary_shape.direction ? null : t("missingDirection"),
                        ]
                          .filter(Boolean)
                          .join(t("listSeparator"))}
                  </li>
                ) : null}
                {moves.length ? (
                  <li>
                    {t("movesLine", { count: moves.length })}
                    <ul className="mt-1 space-y-1">
                      {moves.slice(0, 3).map((m) => (
                        <li key={m.field_path} className="text-ink-500">
                          {t("moveItem", {
                            where: m.where,
                            text: `${m.text.slice(0, 28)}${m.text.length > 28 ? "…" : ""}`,
                            from: m.from_index + 1,
                            to: m.to_index + 1,
                            reason: m.reason,
                          })}
                        </li>
                      ))}
                    </ul>
                  </li>
                ) : (
                  <li className="text-ink-500">{t("movesNone")}</li>
                )}
              </ul>
            </div>
          ) : null}
        </div>
      ) : null}
    </section>
  );
}
