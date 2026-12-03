import { apiRequest } from './client';

export type InterviewLevel = 'junior' | 'mid' | 'senior' | 'expert';
export type LevelOption = { key: InterviewLevel; label: string; requirement: string };
export type LevelRecommendation = {
  recommended: InterviewLevel | null;
  reason: string | null;
  levels: LevelOption[];
};
export type MockQuestion = { id: string; stem: string; from_bank: boolean; attempt_count: number };
export type MockSession = {
  id: string;
  profile_id: string;
  mode: string;
  status: string;
  started_at: string;
  questions: MockQuestion[];
};
export type MockSessionListItem = {
  id: string;
  style: string | null;
  started_at: string;
  completed_at: string | null;
  question_count: number;
  has_report: boolean;
};
/** Mirrors `MockReportResponse` in schemas/coach.py. Every field the reviewer returns is here:
 * the report page is the product's most important screen, and a field the type omits is a
 * finding the user never sees. */
export type MockReportFix = { severity: 'must' | 'suggest' | 'nit'; text: string };
export type MockReportReference = {
  text: string;
  source: string | null;
  /** "sourced" when the fact was found in the profile; "pending" when it was not. */
  status: 'sourced' | 'pending';
};
export type MockReportFollowUp = { question_id: string; stem: string; answer: string };
export type MockReportQuestion = {
  question_id: string;
  stem: string;
  answer: string;
  follow_ups: MockReportFollowUp[];
  skipped: boolean;
  scores: Record<string, number | null>;
  /** What the candidate said that each dimension's score rests on, word for word. */
  evidence: Record<string, string>;
  praise: string | null;
  fixes: MockReportFix[];
  reference: MockReportReference[];
};
export type MockReport = {
  mock_session_id: string;
  status: 'active' | 'pending' | 'failed' | 'ready';
  can_retry: boolean;
  style: string | null;
  started_at: string;
  completed_at: string | null;
  ended_reason: string | null;
  ended_early: boolean;
  message: string | null;
  overall: Record<string, number | null>;
  /** rejected_evidence | pending_facts | rejected_quotes — what the reviewer had to throw out. */
  checks: Record<string, number>;
  /** A warm-up gets the brief report: averages and suggestions, no per-question detail. */
  brief: boolean;
  summary: {
    verdict: string;
    strengths: { text: string; quote: string | null }[];
    priorities: { text: string; quote: string | null }[];
  } | null;
  readiness: {
    tier: 'need_more' | 'targeted' | 'ready' | 'solid';
    label: string;
    statement: string;
    basis: string[];
  } | null;
  /** A regenerated review more than 2 points off the previous one keeps both: 待复核. */
  needs_review: boolean;
  questions: MockReportQuestion[];
  /** Null when fewer than ten questions were asked. */
  trend: { first_five: number | null; last_five: number | null } | null;
  coverage: { total: number; asked: number; meet: number } | null;
  suggestions: { dimension: string; label: string; average: number; practice: string; question_id: string | null }[];
};

export function getLevelRecommendation(profileId: string): Promise<LevelRecommendation> {
  return apiRequest<LevelRecommendation>(`/coach/mock/level-recommendation?profile_id=${encodeURIComponent(profileId)}`);
}

export function createMockSession(profileId: string, level: InterviewLevel): Promise<MockSession> {
  return apiRequest<MockSession>('/coach/mock/sessions', {
    method: 'POST',
    body: JSON.stringify({ profile_id: profileId, mode: 'warmup', kind: 'warmup', style: 'gentle', level }),
  });
}

export function getMockSession(sessionId: string): Promise<MockSession> {
  return apiRequest<MockSession>(`/coach/mock/sessions/${encodeURIComponent(sessionId)}`);
}

export function saveMockAnswer(sessionId: string, questionId: string, userAnswer: string): Promise<{ attempt_id: string; question_id: string }> {
  return apiRequest<{ attempt_id: string; question_id: string }>(
    `/coach/questions/${encodeURIComponent(questionId)}/attempts`,
    { method: 'POST', body: JSON.stringify({ user_answer: userAnswer, mock_session_id: sessionId }) },
  );
}

export function completeMockSession(sessionId: string): Promise<MockSession> {
  return apiRequest<MockSession>(`/coach/mock/sessions/${encodeURIComponent(sessionId)}/complete`, { method: 'POST' });
}

export function listMockSessions(profileId: string): Promise<{ mock_sessions: MockSessionListItem[] }> {
  return apiRequest<{ mock_sessions: MockSessionListItem[] }>(`/coach/profiles/${encodeURIComponent(profileId)}/mock-sessions`);
}

/** Live map of a running agent interview: what the interviewer has asked and what stage we are at.
 * Mirrors MockProgressResponse on the server (web lib/api/coach.ts is the reference). */
export type MockProgress = {
  style: string | null;
  status: string;
  started_at: string | null;
  /** opening | experience | core | scenario | candidate_qa */
  stage: string;
  suggested_stage: string;
  stage_counts: Record<string, number>;
  candidate_qa: boolean;
  asked_main: number;
  main_limit: number;
  remaining_main: number;
  must_have: string[];
  covered: string[];
  uncovered: string[];
  current_question_id: string | null;
  skipped: number;
  swaps_left: number;
};

export function getMockProgress(sessionId: string): Promise<MockProgress> {
  return apiRequest<MockProgress>(`/coach/mock/sessions/${encodeURIComponent(sessionId)}/progress`);
}

export function getMockReport(sessionId: string): Promise<MockReport> {
  return apiRequest<MockReport>(`/coach/mock/sessions/${encodeURIComponent(sessionId)}/report`);
}

export function retryMockReport(sessionId: string): Promise<MockReport> {
  return apiRequest<MockReport>(`/coach/mock/sessions/${encodeURIComponent(sessionId)}/report/retry`, { method: 'POST' });
}
