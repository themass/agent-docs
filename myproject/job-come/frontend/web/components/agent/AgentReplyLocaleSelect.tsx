"use client";

import { useTranslations } from "next-intl";

import type { AgentReplyLocale } from "@/lib/agent-locale";
import { Select } from "@/components/ui/Select";

type Props = {
  value: AgentReplyLocale;
  onChange: (locale: AgentReplyLocale) => void;
  disabled?: boolean;
};

export function AgentReplyLocaleSelect({ value, onChange, disabled }: Props) {
  const t = useTranslations("workbench.agent.replyLocale");
  return (
    <label className="inline-flex items-center gap-1 text-xs text-ink-500">
      <span className="sr-only">{t("aria")}</span>
      <Select
        value={value}
        disabled={disabled}
        onChange={(e) => onChange(e.target.value === "en-US" ? "en-US" : "zh-CN")}
        selectClassName="h-7 py-0 pl-2 text-xs font-medium shadow-none"
        title={t("title")}
      >
        <option value="zh-CN">{t("zh")}</option>
        <option value="en-US">{t("en")}</option>
      </Select>
    </label>
  );
}
