"use client";

import { useLocale, useTranslations } from "next-intl";
import { useCallback, useEffect, useState } from "react";

import { Link } from "@/i18n/navigation";
import {
  deleteResumeVersion,
  listResumeVersions,
  resumeVersionViewUrl,
  type ResumeVersionExport,
  type ResumeVersionGroup,
  type ResumeVersionItem,
} from "@/lib/api/resume-versions";
import { useAuth } from "@/lib/auth/AuthProvider";
import { userFacingApiError } from "@/lib/api/user-error";
import { formatDateTime } from "@/lib/datetime";

const FORMAT_LABEL: Record<ResumeVersionExport["format"], string> = {
  pdf: "pdf",
  docx: "docx",
  html: "html",
};

const LEVEL_LABEL: Record<ResumeVersionItem["elevation_level"], string> = {
  conservative: "conservative",
  standard: "standard",
  elevated: "elevated",
};

const REVIEW_TONE: Record<ResumeVersionItem["reviewer_status"], string> = {
  passed: "badge-success",
  failed: "badge-warn",
  pending: "badge-neutral",
};

function ExportChip({ item }: { item: ResumeVersionExport }) {
  const t = useTranslations("workbench.resumeVersions");
  const name = t(`formats.${FORMAT_LABEL[item.format]}`);
  if (item.status === "done" && item.download_url) {
    return (
      <a href={item.download_url} className="btn btn-sm btn-secondary" download>
        {t("download", { format: name })}
      </a>
    );
  }
  if (item.status === "processing" || item.status === "pending") {
    return <span className="badge badge-brand">{t("generating", { format: name })}</span>;
  }
  return (
    <span className="badge badge-warn" title={item.error_message ?? undefined}>
      {t("generateFailed", { format: name })}
    </span>
  );
}

function VersionRow({
  version,
  busy,
  onDelete,
}: {
  version: ResumeVersionItem;
  busy: boolean;
  onDelete: (version: ResumeVersionItem) => void;
}) {
  const t = useTranslations("workbench.resumeVersions");
  const locale = useLocale();
  const reviewTone = REVIEW_TONE[version.reviewer_status];
  return (
    <li className="flex flex-col gap-2 border-t border-surface-border py-3 first:border-t-0 sm:flex-row sm:items-center sm:justify-between">
      <div className="min-w-0">
        <p className="truncate text-sm font-medium text-ink-900">
          {version.job
            ? `${version.job.title} · ${version.job.company}`
            : t("genericVersion")}
        </p>
        <p className="mt-0.5 flex flex-wrap gap-x-3 gap-y-1 text-xs text-ink-500">
          <span>{formatDateTime(version.created_at, locale)}</span>
          <span>{t("leveled", { level: t(`levels.${LEVEL_LABEL[version.elevation_level]}`) })}</span>
          <span>{version.locale}</span>
          <span className={`badge ${reviewTone}`}>
            {t(`review.${version.reviewer_status}`)}
          </span>
        </p>
        <div className="mt-2 flex flex-wrap gap-1.5">
          {version.exports.length === 0 ? (
            <span className="text-xs text-ink-400">{t("noExports")}</span>
          ) : (
            version.exports.map((item) => <ExportChip key={item.id} item={item} />)
          )}
        </div>
      </div>
      <div className="flex shrink-0 gap-2">
        <a href={resumeVersionViewUrl(version.id)} target="_blank" rel="noreferrer" className="btn btn-sm btn-ghost">
          {t("view")}
        </a>
        <button
          type="button"
          onClick={() => onDelete(version)}
          disabled={busy}
          className="btn btn-sm btn-ghost text-danger-700 hover:bg-danger-50 hover:text-danger-700"
        >
          {t("delete")}
        </button>
      </div>
    </li>
  );
}

function ProfileGroup({
  group,
  busyId,
  onDelete,
}: {
  group: ResumeVersionGroup;
  busyId: string | null;
  onDelete: (version: ResumeVersionItem) => void;
}) {
  const t = useTranslations("workbench.resumeVersions");
  const name = group.contact_name?.trim() || t("unnamedProfile");
  return (
    <section className="card card-pad">
      <header className="flex flex-wrap items-center gap-2">
        <h2 className="text-sm font-semibold text-ink-900">{name}</h2>
        {group.is_active ? <span className="badge badge-brand">{t("activeProfile")}</span> : null}
        <span className="ml-auto text-xs text-ink-500">
          {t("versionCount", { count: group.versions.length })}
        </span>
      </header>
      {group.versions.length === 0 ? (
        <p className="mt-3 text-sm text-ink-500">{t("noVersionsForProfile")}</p>
      ) : (
        <ul className="mt-2">
          {group.versions.map((version) => (
            <VersionRow key={version.id} version={version} busy={busyId === version.id} onDelete={onDelete} />
          ))}
        </ul>
      )}
    </section>
  );
}

export default function ResumeVersionsPage() {
  const { context, loading: authLoading } = useAuth();
  const t = useTranslations("workbench.resumeVersions");
  const locale = useLocale();
  const signedIn = context?.actor === "user";
  const [groups, setGroups] = useState<ResumeVersionGroup[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [busyId, setBusyId] = useState<string | null>(null);

  const load = useCallback(async () => {
    setError(null);
    try {
      const data = await listResumeVersions();
      setGroups(data.groups);
    } catch (err) {
      setError(userFacingApiError(err, t("loadError"), locale));
    }
  }, []);

  useEffect(() => {
    if (signedIn) void load();
  }, [signedIn, load]);

  async function remove(version: ResumeVersionItem) {
    const label = version.job ? `${version.job.title} · ${version.job.company}` : t("genericVersionLabel");
    const exported = version.exports.length > 0;
    const message = exported
      ? t("deleteWithExports", { label })
      : t("deletePlain", { label });
    if (!window.confirm(message)) return;
    setBusyId(version.id);
    setError(null);
    setNotice(null);
    try {
      await deleteResumeVersion(version.id);
      setGroups((prev) =>
        prev?.map((g) => ({ ...g, versions: g.versions.filter((v) => v.id !== version.id) })) ?? prev,
      );
      setNotice(t("deleted"));
    } catch (err) {
      setError(userFacingApiError(err, t("deleteError"), locale));
    } finally {
      setBusyId(null);
    }
  }

  if (authLoading) return <p className="text-sm text-ink-500">{t("loading")}</p>;
  if (!signedIn) {
    return (
      <div className="card bg-sheen mx-auto max-w-md px-6 py-10 text-center">
        <p className="text-sm text-ink-600">
          {t("loginPrefix")}{" "}
          <Link className="font-medium text-brand-700 hover:text-brand-800" href="/auth/login">
            {t("loginLink")}
          </Link>{" "}
          {t("loginSuffix")}
        </p>
      </div>
    );
  }

  const total = groups?.reduce((sum, g) => sum + g.versions.length, 0) ?? 0;

  return (
    <div className="mx-auto flex w-full max-w-4xl flex-col gap-4">
      <div className="flex flex-wrap items-end justify-between gap-2">
        <div>
          <h1 className="text-lg font-semibold text-ink-900">{t("title")}</h1>
          <p className="mt-1 text-xs text-ink-500">
            {t("description")}
          </p>
        </div>
        <Link href="/resume-agent" className="btn btn-sm btn-primary">
          {t("optimize")}
        </Link>
      </div>

      {error ? (
        <p className="notice notice-danger text-sm" role="alert">{error}</p>
      ) : null}
      {notice ? (
        <p className="notice notice-success text-sm" role="status">{notice}</p>
      ) : null}

      {groups === null && !error ? <p className="text-sm text-ink-500">{t("loadingVersions")}</p> : null}

      {groups !== null && total === 0 ? (
        <div className="card card-pad text-center">
          <p className="text-sm text-ink-600">{t("emptyTitle")}</p>
          <p className="mt-1 text-xs text-ink-500">{t("emptyHint")}</p>
        </div>
      ) : null}

      {total > 0
        ? groups?.map((group) => (
            <ProfileGroup key={group.profile_id} group={group} busyId={busyId} onDelete={remove} />
          ))
        : null}
    </div>
  );
}
