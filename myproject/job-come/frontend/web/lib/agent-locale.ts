import { isReplyLocale, type ReplyLocale } from "@/lib/locale";

/** Reply language for agent chat. Kept separate from the UI locale by design. */
export type AgentReplyLocale = ReplyLocale;

export const AGENT_REPLY_LOCALE_KEY = "jc-agent-reply-locale";

export function readAgentReplyLocale(): AgentReplyLocale {
  if (typeof window === "undefined") return "zh-CN";
  const stored = window.localStorage.getItem(AGENT_REPLY_LOCALE_KEY);
  return isReplyLocale(stored) ? stored : "zh-CN";
}

export function writeAgentReplyLocale(locale: AgentReplyLocale): void {
  if (typeof window === "undefined") return;
  window.localStorage.setItem(AGENT_REPLY_LOCALE_KEY, locale);
}
