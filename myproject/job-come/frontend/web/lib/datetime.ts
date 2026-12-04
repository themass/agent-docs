/** `年-月-日 时:分:秒`, zero-padded, local time — stable across locales/browsers. */
export function formatDateTime(iso: string | null | undefined, _locale = "zh-CN"): string {
  if (!iso) return "—";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  const p = (n: number) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())} ${p(d.getHours())}:${p(d.getMinutes())}:${p(d.getSeconds())}`;
}

export function formatShortDateTime(iso: string | null | undefined, locale = "zh-CN"): string {
  if (!iso) return "";
  try {
    const d = new Date(iso);
    if (Number.isNaN(d.getTime())) return "";
    return d.toLocaleString(locale, {
      month: "short",
      day: "numeric",
      hour: "2-digit",
      minute: "2-digit",
    });
  } catch {
    return "";
  }
}

export function formatNumber(value: number | null | undefined, locale = "zh-CN"): string {
  if (value == null || Number.isNaN(value)) return "—";
  return value.toLocaleString(locale);
}
