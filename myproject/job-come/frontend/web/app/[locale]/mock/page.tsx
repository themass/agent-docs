import { redirect } from "@/i18n/navigation";

export default async function MockRedirectPage({
  searchParams,
  params,
}: {
  searchParams: Promise<{ job_id?: string }>;
  params: Promise<{ locale: string }>;
}) {
  const [{ locale }, sp] = await Promise.all([params, searchParams]);
  const q = sp.job_id ? `?job_id=${encodeURIComponent(sp.job_id)}` : "";
  redirect({ href: `/coach-agent${q}`, locale });
}
