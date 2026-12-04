import { useTranslations } from "next-intl";
import type { ReactNode } from "react";

import { Link } from "@/i18n/navigation";

type Props = {
  title: string;
  subtitle?: string;
  children: ReactNode;
  /** Rendered under the card, usually the cross-link to the other auth page. */
  footer?: ReactNode;
};

/**
 * Shared frame for every /auth page.
 *
 * Two columns on large screens: the form on the left, a short value recap on the
 * right. The recap exists because these pages are the first thing a new user
 * sees, and a bare form gives no reason to finish signing up.
 */
export function AuthShell({ title, subtitle, children, footer }: Props) {
  const t = useTranslations("auth.shell");
  const tc = useTranslations("common");
  const items = [
    { title: t("point1Title"), desc: t("point1Desc") },
    { title: t("point2Title"), desc: t("point2Desc") },
    { title: t("point3Title"), desc: t("point3Desc") },
  ];

  return (
    <div className="flex flex-1 items-center justify-center py-6 sm:py-10">
      <div className="grid w-full max-w-4xl gap-8 lg:grid-cols-[minmax(0,26rem)_minmax(0,1fr)] lg:items-center">
        <div className="card bg-sheen p-6 sm:p-8">
          <Link
            href="/resume-agent"
            className="inline-flex items-center gap-2 text-sm font-semibold tracking-tight text-ink-900"
          >
            <span className="flex h-7 w-7 items-center justify-center rounded-lg bg-brand-600 text-xs font-bold text-white shadow-brand">
              JC
            </span>
            {tc("productName")}
          </Link>

          <h1 className="mt-6 text-2xl font-semibold tracking-tight text-ink-900">{title}</h1>
          {subtitle ? (
            <p className="mt-1.5 max-w-prose text-sm leading-relaxed text-ink-500">{subtitle}</p>
          ) : null}

          <div className="mt-6">{children}</div>

          {footer ? (
            <div className="mt-6 border-t border-surface-border pt-4 text-center text-sm text-ink-500">
              {footer}
            </div>
          ) : null}
        </div>

        <aside className="hidden lg:block">
          <p className="label-meta">{t("tagline")}</p>
          <h2 className="mt-2 text-2xl font-semibold leading-snug tracking-tight text-ink-900">
            {t("headlineLine1")}
            <br />
            {t("headlineLine2")}
          </h2>
          <ul className="mt-6 space-y-4">
            {items.map((item) => (
              <li key={item.title} className="flex gap-3">
                <span
                  aria-hidden
                  className="mt-1 flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-brand-50 text-brand-600 ring-1 ring-inset ring-brand-100"
                >
                  <svg viewBox="0 0 16 16" className="h-3 w-3" fill="currentColor">
                    <path d="M6.2 11.3 3.4 8.5l1.13-1.13 1.67 1.67 4.27-4.27L11.6 5.9 6.2 11.3Z" />
                  </svg>
                </span>
                <div>
                  <p className="text-sm font-medium text-ink-900">{item.title}</p>
                  <p className="mt-0.5 max-w-prose text-xs leading-relaxed text-ink-500">
                    {item.desc}
                  </p>
                </div>
              </li>
            ))}
          </ul>
        </aside>
      </div>
    </div>
  );
}
