import type { AgentSessionListItem } from "@/lib/api/agent";
import { AGENTS } from "@/lib/agents";
import { formatDateTime } from "@/lib/datetime";
import { isChineseLocale } from "@/lib/locale";

/** Agent panel header: keep the subtitle line to one short label (narrow rail). */
export const AGENT_HEADER_LABEL_MAX = 6;

export function truncateAgentHeaderLabel(text: string, max = AGENT_HEADER_LABEL_MAX): string {
  const t = text.trim().replace(/\s+/g, " ");
  if (!t) return t;
  if (t.length <= max) return t;
  return `${t.slice(0, max)}…`;
}

/** English display names for the three agents, mirroring `nav.agents.*` in the catalog. */
const AGENT_NAME_EN: Record<string, string> = {
  resume: "Resume agent",
  coach: "Interview coach",
  apply: "Application manager",
};

/** Primary line in session history — never the raw session id. */
export function sessionListTitle(
  session: AgentSessionListItem,
  locale = "zh-CN",
): string {
  const title = session.title?.trim();
  if (title) return title;
  const agent = AGENTS.find((a) => a.roleId === session.role_id);
  if (!agent) return isChineseLocale(locale) ? "智能体对话" : "Agent chat";
  return isChineseLocale(locale)
    ? `${agent.name}对话`
    : `${AGENT_NAME_EN[agent.nameKey] ?? "Agent"} chat`;
}

/** Secondary line: time only (id is dev-only). */
export function sessionListMeta(session: AgentSessionListItem, _locale = "zh-CN"): string {
  return formatDateTime(session.updated_at);
}

export function sessionHeaderSubtitle(
  sessions: AgentSessionListItem[],
  sessionId: string | null,
  firstUserLine?: string | null,
  locale = "zh-CN",
): string {
  if (!sessionId) return isChineseLocale(locale) ? "新对话" : "New chat";
  const fromApi = sessions.find((s) => s.id === sessionId)?.title?.trim();
  if (fromApi) return truncateAgentHeaderLabel(fromApi);
  const local = firstUserLine?.trim().replace(/\s+/g, " ");
  if (local) return truncateAgentHeaderLabel(local);
  return isChineseLocale(locale) ? "新对话" : "New chat";
}
