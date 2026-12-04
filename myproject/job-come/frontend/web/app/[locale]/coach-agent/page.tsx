"use client";

import { useTranslations } from "next-intl";
import { Suspense, useCallback, useState } from "react";
import { useSearchParams } from "next/navigation";

import { Link, usePathname, useRouter } from "@/i18n/navigation";

import { AgentWorkbench } from "@/components/agent/AgentWorkbench";
import { CoachFlywheel } from "@/components/coach/CoachFlywheel";
import { MockBar } from "@/components/coach/MockBar";
import { EmailVerificationBanner } from "@/components/auth/EmailVerificationBanner";
import { useMockProgress } from "@/hooks/useMockProgress";
import { useAuth } from "@/lib/auth/AuthProvider";
import { forgetStoredChat } from "@/lib/agent-chat-store";

function CoachAgentInner() {
  const { context, loading } = useAuth();
  const t = useTranslations("workbench.coach");
  const router = useRouter();
  const pathname = usePathname();
  const searchParams = useSearchParams();
  const profileId = context?.active_profile_id ?? null;
  const jobId = searchParams.get("job_id");
  const [mockSessionId, setMockSessionId] = useState<string | null>(null);
  // Bumped when a new interview starts, so the chat is shown fresh (see forgetStoredChat).
  const [chatEpoch, setChatEpoch] = useState(0);
  // The round that has just ended, however it ended, and the job and profile it was for. Its report
  // is on the way, and the notice about it is only for the page it was started on.
  const [ended, setEnded] = useState<{ id: string; jobId: string | null; profileId: string | null } | null>(null);
  const endedId = ended && ended.jobId === jobId && ended.profileId === profileId ? ended.id : null;
  const [autoStart, setAutoStart] = useState<{ id: string; message: string } | null>(null);
  const practiceQid = searchParams.get("practice");
  // Arrived from the archive page: the coach records a real interview instead of running a mock.
  const intent = searchParams.get("intent") === "archive" ? "archive" : null;

  // Whoever ends a round (the candidate, the interviewer's own end tool, the idle timeout), the page
  // leaves it the same way: the round stops being the one answers are recorded to, and the report
  // notice shows. The server is the only one who knows, so this runs when the server says so.
  const handleEnded = useCallback(
    (id: string) => {
      setEnded({ id, jobId, profileId });
      setMockSessionId((current) => (current === id ? null : current));
    },
    [jobId, profileId],
  );
  const reader = useMockProgress(mockSessionId, handleEnded);

  // The job lives in the URL, so a link to this page with a job already set still opens on it.
  function changeJob(id: string | null) {
    const params = new URLSearchParams(searchParams.toString());
    if (id) params.set("job_id", id);
    else params.delete("job_id");
    const query = params.toString();
    router.replace(query ? `${pathname}?${query}` : pathname);
  }

  const subtitle = jobId ? t("subtitleJob") : t("subtitleGeneral");

  return (
    <div className="flex min-h-0 flex-1 flex-col space-y-3">
      <EmailVerificationBanner />
      {loading ? <p className="text-sm text-ink-500">{t("loading")}</p> : null}
      <AgentWorkbench
        key={chatEpoch}
        pageKey={`coach-agent-${jobId ?? "general"}`}
        title={t("title")}
        subtitle={subtitle}
        profileId={profileId}
        jobId={jobId}
        uiContext={{
          page: "coach-agent",
          step: "mock",
          focus: null,
          mock_session_id: mockSessionId,
          intent,
        }}
        roleId="coach-mock"
        thinkingLabel={t("thinking")}
        autoStart={autoStart}
        disabled={context?.actor !== "user"}
        placeholder={t("placeholder")}
        conversationTop={(agent) =>
          mockSessionId ? (
            <MockBar
              sessionId={mockSessionId}
              conversation={agent}
              progress={reader}
              onEnded={handleEnded}
            />
          ) : null
        }
        conversationBottom={
          endedId ? (
            <div className="notice notice-success text-sm">
              <span>
                {t("endedNotice")}
                <Link href={`/mock-reports/${endedId}`} className="ml-1 font-medium underline">
                  {t("viewReport")}
                </Link>
              </span>
            </div>
          ) : null
        }
      >
        <CoachFlywheel
          profileId={profileId}
          jobId={jobId}
          practiceQid={practiceQid}
          onSessionChange={(id) => {
            setMockSessionId(id);
            // A new round replaces the notice about the last one.
            if (id) setEnded(null);
          }}
          onJobChange={changeJob}
          onStarted={(started) => {
            // A new interview gets a new chat: the old chat's thread still holds the last interview.
            forgetStoredChat(window.localStorage, `coach-agent-${jobId ?? "general"}`, profileId);
            setChatEpoch((n) => n + 1);
            setAutoStart({ id: started.id, message: t("autoStartMessage") });
          }}
          onFinished={handleEnded}
          progress={reader.progress}
          endedId={endedId}
          disabled={context?.actor !== "user"}
        />
      </AgentWorkbench>
    </div>
  );
}

export default function CoachAgentPage() {
  const t = useTranslations("workbench.coach");
  return (
    <Suspense fallback={<p className="text-sm text-ink-500">{t("loading")}</p>}>
      <CoachAgentInner />
    </Suspense>
  );
}
