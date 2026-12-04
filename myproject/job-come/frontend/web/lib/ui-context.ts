export type AgentUiFocusKind =
  | "experience"
  | "project"
  | "highlight"
  | "education"
  | "skills"
  | "summary"
  | "preview-experience";

export type AgentUiFocus = {
  path: string;
  kind: AgentUiFocusKind;
  label: string;
  excerpt?: string;
};

export type AgentUiContext = {
  page: string;
  step: string;
  focus: AgentUiFocus | null;
  mock_session_id?: string | null;
  /** What the user came to do, when the page knows it: the coach's role switches on it. */
  intent?: "archive" | null;
};

export function experienceLabel(
  company: string,
  title: string,
  t?: (key: string) => string,
): string {
  return [
    company.trim() || (t ? t("utils.companyPending") : "公司待补充"),
    title.trim() || (t ? t("utils.titlePending") : "职位待补充"),
  ].join(" · ");
}

export function formatUiFocusChip(ctx: AgentUiContext | null): string | null {
  const label = ctx?.focus?.label?.trim();
  return label || null;
}
