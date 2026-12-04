"use client";

import { useTranslations } from "next-intl";

import type { AgentReplyLocale } from "@/lib/agent-locale";
import { REPLY_LOCALES, REPLY_LOCALE_META, isReplyLocale } from "@/lib/locale";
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
        onChange={(e) => {
          const next = e.target.value;
          if (isReplyLocale(next)) onChange(next);
        }}
        selectClassName="h-7 py-0 pl-2 text-xs font-medium shadow-none"
        title={t("title")}
      >
        {REPLY_LOCALES.map((code) => (
          <option key={code} value={code}>
            {REPLY_LOCALE_META[code].nativeName}
          </option>
        ))}
      </Select>
    </label>
  );
}
