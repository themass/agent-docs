import { useCallback, useEffect, useRef, useState } from 'react';
import { ActivityIndicator, Pressable, ScrollView, StyleSheet, Text, View } from 'react-native';
import { router, useLocalSearchParams } from 'expo-router';
import { Ionicons } from '@expo/vector-icons';
import { SafeAreaView } from 'react-native-safe-area-context';
import { Button } from 'react-native-paper';
import { ApiError } from '../../api/client';
import { getMockReport, retryMockReport, type MockReport, type MockReportQuestion } from '../../api/interviewApi';
import { nextPoll, START, type PollStop, type PollState } from '../../profile/reportPoll';
import { useI18n, translate } from '../../i18n';
import type { MessageKey } from '../../i18n/types';
import { theme } from '../../theme';

/** The five dimensions the server actually scores (schemas/coach.py). The old mobile page had
 * invented extra labels (clarity/depth/ownership/result/evidence) that the server never sends,
 * so a null dimension rendered under a name nobody would recognise. */
const DIMENSION_KEYS: Record<string, MessageKey> = {
  structure: 'report.dimension.structure', relevance: 'report.dimension.relevance', depth: 'report.dimension.depth',
  communication: 'report.dimension.communication', reflection: 'report.dimension.reflection',
};

const STYLE_KEYS: Record<string, MessageKey> = {
  gentle: 'report.style.gentle', standard: 'report.style.standard', pressure: 'report.style.pressure', deep: 'report.style.deep',
};

const ENDED_KEYS: Record<string, MessageKey> = {
  completed: 'report.ended.completed', user_ended: 'report.ended.user_ended', timeout: 'report.ended.timeout', superseded: 'report.ended.superseded',
};

const SEVERITY_LABELS: Record<string, { key: MessageKey; color: string; bg: string }> = {
  must: { key: 'report.severity.must', color: theme.colors.danger, bg: '#FEF3F2' },
  suggest: { key: 'report.severity.suggest', color: theme.colors.warning, bg: '#FFF4E5' },
  nit: { key: 'report.severity.nit', color: theme.colors.muted, bg: '#F1F3F9' },
};

const TIER_COLORS: Record<string, string> = {
  need_more: theme.colors.danger, targeted: theme.colors.warning, ready: theme.colors.primary, solid: theme.colors.success,
};

function formatDateTime(iso: string | null): string {
  if (!iso) return '—';
  const match = /^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2})/.exec(iso);
  return match ? `${match[1]}-${match[2]}-${match[3]} ${match[4]}:${match[5]}` : iso.slice(0, 16);
}

/**
 * The full interview debrief - the product's most important screen. It shows what the
 * reviewer (not the interviewer) concluded: readiness tier with its basis, the verdict,
 * strengths and priorities with the candidate's own quotes, five dimension scores, the
 * early-vs-late trend, must-have coverage, practice suggestions, and every question with
 * the answer, follow-ups, per-dimension scores, the evidence quotes behind them, fixes and
 * the reference points with their sourcing status. A brief report (warm-up) is explained as
 * such instead of implying detail was withheld.
 */
export default function InterviewReportRoute() {
  const { sessionId } = useLocalSearchParams<{ sessionId: string }>();
  const { t } = useI18n();
  const [report, setReport] = useState<MockReport | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [pollStopped, setPollStopped] = useState<PollStop | null>(null);
  const pollState = useRef<PollState>(START);

  const load = useCallback(async () => {
    if (!sessionId) return;
    try { const data = await getMockReport(sessionId); setReport(data); setError(null); setPollStopped(null); }
    catch (cause) { setError(cause instanceof Error ? cause.message : translate('report.errorLoad')); }
  }, [sessionId]);

  useEffect(() => {
    const timer = setTimeout(() => { void load(); }, 0);
    return () => clearTimeout(timer);
  }, [load]);

  // The web report page polls with backoff, stops on a 4xx refusal, and gives up after ten
  // minutes saying so - a flat 5s retry forever is how a dead session burns battery.
  const pending = report?.status === 'pending';
  useEffect(() => {
    if (!pending) return;
    let cancelled = false;
    let timer: ReturnType<typeof setTimeout> | undefined;
    pollState.current = START;

    const schedule = (outcome: { ok: true } | { ok: false; status: number | null }) => {
      const step = nextPoll(pollState.current, outcome);
      pollState.current = step.state;
      if (step.stopped) { setPollStopped(step.stopped); return; }
      timer = setTimeout(poll, step.delayMs ?? 0);
    };
    const poll = () => {
      getMockReport(sessionId).then((data) => {
        if (cancelled) return;
        setReport(data);
        setPollStopped(null);
        schedule({ ok: true });
      }).catch((err: unknown) => {
        if (cancelled) return;
        schedule({ ok: false, status: err instanceof ApiError ? err.status : null });
      });
    };
    const first = nextPoll(START, { ok: true });
    timer = setTimeout(poll, first.delayMs ?? 0);
    return () => { cancelled = true; if (timer) clearTimeout(timer); };
  }, [pending, sessionId]);

  async function retry() {
    if (!sessionId) return;
    setBusy(true); setError(null);
    try { setReport(await retryMockReport(sessionId)); }
    catch (cause) { setError(cause instanceof Error ? cause.message : t('report.errorRetry')); }
    finally { setBusy(false); }
  }

  return (
    <SafeAreaView style={styles.safe} edges={['top']}>
      <View style={styles.header}>
        <Pressable accessibilityRole="button" onPress={() => router.back()} hitSlop={12} style={styles.back}>
          <Ionicons name="chevron-back" size={22} color={theme.colors.ink} />
        </Pressable>
        <Text style={styles.headerTitle}>{t('report.headerTitle')}</Text>
      </View>
      <ScrollView contentContainerStyle={styles.content}>
        <Text style={styles.subTitle}>{t('report.subTitle')}</Text>
        {error ? <View style={styles.errorBox}><Text style={styles.errorText}>{error}</Text><Button mode="text" onPress={() => void load()}>{t('report.retryRead')}</Button></View> : null}
        {!report && !error ? <Loading text={t('report.loading')} /> : null}

        {report?.status === 'active' ? <Notice title={t('report.activeTitle')} body={t('report.activeBody')} /> : null}

        {report?.status === 'pending' ? (
          <View style={styles.pendingBox}>
            <ActivityIndicator color={theme.colors.primary} />
            <Text style={styles.pendingTitle}>{report.message || t('report.pendingFallback')}</Text>
            {pollStopped === 'rejected' ? <Text style={styles.pendingNote}>{t('report.pendingRejected')}</Text>
              : pollStopped === 'gave_up' ? <Text style={styles.pendingNote}>{t('report.pendingGaveUp')}</Text>
              : <Text style={styles.pendingNote}>{t('report.pendingNote')}</Text>}
          </View>
        ) : null}

        {report?.status === 'failed' ? (
          <View style={styles.failed}>
            <Text style={styles.failedTitle}>{t('report.failedTitle')}</Text>
            <Text style={styles.body}>{report.message || t('report.failedFallback')}</Text>
            {!report.can_retry ? <Text style={styles.pendingNote}>{t('report.failedExhausted')}</Text> : null}
            {report.can_retry ? <Button mode="contained" buttonColor={theme.colors.primary} loading={busy} onPress={() => void retry()}>{busy ? t('report.retrying') : t('report.regenerate')}</Button> : null}
          </View>
        ) : null}

        {report?.status === 'ready' ? <ReadyReport report={report} /> : null}
      </ScrollView>
    </SafeAreaView>
  );
}

function ReadyReport({ report }: { report: MockReport }) {
  const { t } = useI18n();
  return <>
    <View style={styles.metaRow}>
      <Text style={styles.meta}>{t('report.metaStyle', { style: report.style ? t(STYLE_KEYS[report.style] ?? 'report.style.standard') : t('report.style.standard') })}</Text>
      <Text style={styles.meta}>{t('report.metaEnded', { ended: report.ended_early ? t('report.ended.user_ended') : report.ended_reason && ENDED_KEYS[report.ended_reason] ? t(ENDED_KEYS[report.ended_reason]) : '—' })}</Text>
      <Text style={styles.meta}>{t('report.metaStarted', { date: formatDateTime(report.started_at) })}</Text>
    </View>

    {/* Conclusion: the tier is the server's reading of THIS interview, with the reasons it
        rested on. Nothing above the fold is a prediction of a real interview. */}
    {(report.readiness || report.summary) ? (
      <View style={styles.card}>
        {report.readiness ? (
          <View>
            <View style={styles.readinessHead}>
              <View style={[styles.tierPill, { backgroundColor: `${TIER_COLORS[report.readiness.tier] ?? theme.colors.primary}1A` }]}>
                <Text style={[styles.tierText, { color: TIER_COLORS[report.readiness.tier] ?? theme.colors.primary }]}>{report.readiness.label}</Text>
              </View>
              <Text style={styles.readinessStatement}>{report.readiness.statement}</Text>
            </View>
            {report.readiness.basis.length > 0 ? (
              <View style={styles.basisList}>
                {report.readiness.basis.map((line, i) => <Text key={i} style={styles.basisLine}>· {line}</Text>)}
              </View>
            ) : null}
          </View>
        ) : null}
        {report.summary?.verdict ? <Text style={styles.verdict}>{report.summary.verdict}</Text> : null}
        {(report.summary?.strengths.length || report.summary?.priorities.length) ? (
          <View style={styles.twoCol}>
            <FeedbackList title={t('report.strengths')} items={report.summary?.strengths ?? []} tone="success" />
            <FeedbackList title={t('report.priorities')} items={report.summary?.priorities ?? []} tone="primary" />
          </View>
        ) : null}
        {(report.checks.rejected_quotes ?? 0) > 0 ? (
          <Text style={styles.finePrint}>{t('report.rejectedQuotes', { count: report.checks.rejected_quotes })}</Text>
        ) : null}
        {report.needs_review ? (
          <Text style={styles.finePrint}>{t('report.needsReview')}</Text>
        ) : null}
        <Text style={styles.finePrint}>{t('report.disclaimer')}</Text>
      </View>
    ) : null}

    {/* Five dimension scores. null renders as 「—」: no quotable words, no score. */}
    <View style={styles.card}>
      <Text style={styles.sectionTitle}>{t('report.dimensionsTitle')}</Text>
      <View style={styles.scoreGrid}>
        {Object.entries(DIMENSION_KEYS).map(([key, labelKey]) => {
          const value = report.overall[key] ?? null;
          return (
            <View key={key} style={styles.scoreTile}>
              <Text style={styles.scoreTileLabel}>{t(labelKey)}</Text>
              <Text style={styles.scoreTileValue}>{value == null ? '—' : value}</Text>
              <View style={styles.scoreTrack}><View style={[styles.scoreFill, { width: `${Math.max(0, Math.min(100, Number(value ?? 0) * 10))}%` }]} /></View>
            </View>
          );
        })}
      </View>
      <Text style={styles.finePrint}>{t('report.dimensionDashNote')}</Text>
      {(report.checks.rejected_evidence ?? 0) > 0 ? (
        <Text style={styles.finePrint}>{t('report.rejectedEvidence', { count: report.checks.rejected_evidence })}</Text>
      ) : null}
      {(report.checks.pending_facts ?? 0) > 0 ? (
        <Text style={styles.finePrint}>{t('report.pendingFacts', { count: report.checks.pending_facts })}</Text>
      ) : null}
    </View>

    {report.trend && report.trend.first_five != null && report.trend.last_five != null ? (
      <View style={styles.card}>
        <Text style={styles.sectionTitle}>{t('report.trendTitle')}</Text>
        <Text style={styles.body}>
          {t('report.trendComparison', { first: report.trend.first_five, last: report.trend.last_five })}
          <Text style={styles.muted}>
            {' '}
            {report.trend.last_five - report.trend.first_five >= 1 ? t('report.trendImproving') : report.trend.last_five - report.trend.first_five <= -1 ? t('report.trendDeclining') : t('report.trendSteady')}
          </Text>
        </Text>
      </View>
    ) : null}

    {report.coverage && report.coverage.total > 0 ? (
      <View style={styles.card}>
        <Text style={styles.sectionTitle}>{t('report.coverageTitle')}</Text>
        <Text style={styles.body}>{t('report.coverageBody', { total: report.coverage.total, asked: report.coverage.asked, meet: report.coverage.meet })}</Text>
      </View>
    ) : null}

    {report.suggestions.length > 0 ? (
      <View style={styles.card}>
        <Text style={styles.sectionTitle}>{t('report.suggestionsTitle')}</Text>
        {report.suggestions.map((item) => (
          <View key={`${item.dimension}-${item.question_id ?? ''}`} style={styles.suggestionBox}>
            <Text style={styles.suggestionTitle}>{t('report.suggestionTitle', { label: item.label, average: item.average })}</Text>
            <Text style={styles.body}>{t('report.suggestionPractice', { practice: item.practice })}</Text>
          </View>
        ))}
      </View>
    ) : null}

    {report.brief ? (
      <View style={styles.briefBox}>
        <Ionicons name="information-circle-outline" size={16} color={theme.colors.primary} />
        <Text style={styles.briefText}>{t('report.brief')}</Text>
      </View>
    ) : null}

    {report.questions.length > 0 ? (
      report.questions.map((item, index) => <QuestionBlock key={item.question_id} item={item} index={index} />)
    ) : null}

    <Text style={styles.disclaimer}>{t('report.finalDisclaimer')}</Text>
  </>;
}

function QuestionBlock({ item, index }: { item: MockReportQuestion; index: number }) {
  const { t } = useI18n();
  return (
    <View style={styles.card}>
      <Text style={styles.questionLabel}>{t('report.questionLabel', { number: index + 1 })}</Text>
      <Text style={styles.questionStem}>{item.stem || t('report.questionUnavailable')}</Text>
      <Text style={styles.answerLabel}>{t('report.yourAnswer')}</Text>
      <Text style={styles.answer}>{item.answer || (item.skipped ? t('report.skipped') : t('report.unanswered'))}</Text>
      {(item.follow_ups ?? []).length > 0 ? (
        <View style={styles.followUpWrap}>
          {(item.follow_ups ?? []).map((follow) => (
            <View key={follow.question_id} style={styles.followUp}>
              <Text style={styles.answerLabel}>{t('report.followUp')}</Text>
              <Text style={styles.followUpStem}>{follow.stem}</Text>
              <Text style={styles.answer}>{follow.answer || t('report.unanswered')}</Text>
            </View>
          ))}
        </View>
      ) : null}
      <View style={styles.scoreGridCompact}>
        {Object.entries(DIMENSION_KEYS).map(([key, labelKey]) => {
          const value = item.scores?.[key] ?? null;
          return (
            <View key={key} style={styles.miniScoreTile}>
              <Text style={styles.miniScoreLabel}>{t(labelKey)}</Text>
              <Text style={styles.miniScoreValue}>{value == null ? t('report.undetermined') : value}</Text>
            </View>
          );
        })}
      </View>
      {Object.entries(item.evidence ?? {}).length > 0 ? (
        <View style={styles.evidenceList}>
          {Object.entries(item.evidence ?? {}).map(([key, quote]) => (
            <Text key={key} style={styles.evidenceLine}><Text style={styles.evidenceDim}>{t('report.evidenceBasis', { dimension: DIMENSION_KEYS[key] ? t(DIMENSION_KEYS[key]) : key })}</Text>{t('report.evidenceQuote', { quote })}</Text>
          ))}
        </View>
      ) : null}
      {item.praise ? <Text style={styles.praise}><Text style={styles.praiseLabel}>{t('report.praise')}</Text>{item.praise}</Text> : null}
      {(item.fixes ?? []).length > 0 ? (
        <View>
          <Text style={styles.answerLabel}>{t('report.fixes')}</Text>
          {(item.fixes ?? []).map((fix, i) => {
            const severity = SEVERITY_LABELS[fix.severity] ?? SEVERITY_LABELS.nit;
            return (
              <View key={`${fix.severity}-${i}`} style={styles.fixRow}>
                <View style={[styles.severityTag, { backgroundColor: severity.bg }]}>
                  <Text style={[styles.severityTagText, { color: severity.color }]}>{t(severity.key)}</Text>
                </View>
                <Text style={styles.fixText}>{fix.text}</Text>
              </View>
            );
          })}
        </View>
      ) : null}
      {(item.reference ?? []).length > 0 ? (
        <View style={styles.referenceBox}>
          <Text style={styles.answerLabel}>{t('report.referenceTitle')}</Text>
          {(item.reference ?? []).map((fact, i) => (
            <View key={`${fact.text}-${i}`} style={styles.referenceItem}>
              <Text style={styles.referenceText}>{fact.text}</Text>
              <Text style={styles.referenceSource}>{fact.status === 'sourced' ? t('report.referenceSourced', { source: fact.source ?? t('report.referenceProfile') }) : t('report.referenceMissing')}</Text>
            </View>
          ))}
        </View>
      ) : null}
    </View>
  );
}

function FeedbackList({ title, items, tone }: { title: string; items: { text: string; quote: string | null }[]; tone: 'success' | 'primary' }) {
  const { t } = useI18n();
  if (items.length === 0) return null;
  return (
    <View style={styles.feedbackCol}>
      <Text style={styles.feedbackTitle}>{title}</Text>
      {items.map((item, index) => (
        <View key={`${item.text}-${index}`} style={styles.feedbackRow}>
          <View style={[styles.bullet, tone === 'success' && styles.bulletSuccess]} />
          <View style={styles.feedbackCopy}>
            <Text style={styles.feedbackText}>{index + 1}. {item.text}</Text>
            {item.quote ? <Text style={styles.feedbackQuote}>{t('report.feedbackQuote', { quote: item.quote })}</Text> : null}
          </View>
        </View>
      ))}
    </View>
  );
}

function Loading({ text }: { text: string }) {
  return <View style={styles.loading}><ActivityIndicator color={theme.colors.primary} /><Text style={styles.body}>{text}</Text></View>;
}

function Notice({ title, body }: { title: string; body: string }) {
  return <View style={styles.card}><Text style={styles.sectionTitle}>{title}</Text><Text style={styles.body}>{body}</Text></View>;
}

const styles = StyleSheet.create({
  safe: { flex: 1, backgroundColor: theme.colors.background },
  header: { flexDirection: 'row', alignItems: 'center', gap: 6, paddingHorizontal: 14, paddingVertical: 10 },
  back: { width: 32, height: 32, alignItems: 'center', justifyContent: 'center' },
  headerTitle: { color: theme.colors.ink, fontSize: 18, fontWeight: '700' },
  content: { paddingHorizontal: 21, paddingBottom: 32 },
  subTitle: { color: theme.colors.muted, fontSize: 12, lineHeight: 18, marginBottom: 12 },
  metaRow: { flexDirection: 'row', flexWrap: 'wrap', gap: 4, marginBottom: 12 },
  meta: { color: theme.colors.muted, fontSize: 11 },
  card: { backgroundColor: theme.colors.surface, borderWidth: 1, borderColor: theme.colors.border, borderRadius: 16, padding: 15, marginBottom: 11 },
  sectionTitle: { color: theme.colors.ink, fontSize: 14.5, fontWeight: '700', marginBottom: 10 },
  verdict: { color: theme.colors.ink, fontSize: 13.5, lineHeight: 21, marginBottom: 10 },
  readinessHead: { flexDirection: 'row', alignItems: 'center', gap: 9, marginBottom: 8 },
  tierPill: { borderRadius: 9, paddingHorizontal: 9, paddingVertical: 5 },
  tierText: { fontSize: 12, fontWeight: '700' },
  readinessStatement: { flex: 1, color: theme.colors.ink, fontSize: 13, fontWeight: '600', lineHeight: 19 },
  basisList: { marginTop: 6, gap: 3 },
  basisLine: { color: theme.colors.muted, fontSize: 11, lineHeight: 16 },
  twoCol: { flexDirection: 'row', gap: 12, marginTop: 10 },
  feedbackCol: { flex: 1, gap: 8 },
  feedbackTitle: { color: theme.colors.muted, fontSize: 11.5, fontWeight: '700', marginBottom: 4 },
  feedbackRow: { flexDirection: 'row', alignItems: 'flex-start', gap: 7 },
  bullet: { width: 7, height: 7, borderRadius: 4, backgroundColor: theme.colors.primary, marginTop: 6 },
  bulletSuccess: { backgroundColor: theme.colors.success },
  feedbackCopy: { flex: 1 },
  feedbackText: { color: theme.colors.ink, fontSize: 12, lineHeight: 18 },
  feedbackQuote: { color: theme.colors.muted, fontSize: 11, lineHeight: 16, marginTop: 3 },
  finePrint: { color: theme.colors.muted, fontSize: 10.5, lineHeight: 15, marginTop: 7 },
  scoreGrid: { flexDirection: 'row', flexWrap: 'wrap', gap: 8 },
  scoreTile: { width: '31%', flexGrow: 1, backgroundColor: '#F6F7F9', borderRadius: 10, alignItems: 'center', paddingVertical: 11, minWidth: 96 },
  scoreTileLabel: { color: theme.colors.muted, fontSize: 11, fontWeight: '600' },
  scoreTileValue: { color: theme.colors.ink, fontSize: 17, fontWeight: '700', marginTop: 4 },
  scoreTrack: { width: '70%', height: 5, backgroundColor: '#E8EAF0', borderRadius: 3, overflow: 'hidden', marginTop: 8 },
  scoreFill: { height: 5, backgroundColor: theme.colors.primary, borderRadius: 3 },
  scoreGridCompact: { flexDirection: 'row', flexWrap: 'wrap', gap: 6, marginTop: 12 },
  miniScoreTile: { width: '47%', flexGrow: 1, backgroundColor: '#F6F7F9', borderRadius: 9, alignItems: 'center', paddingVertical: 8, minWidth: 90 },
  miniScoreLabel: { color: theme.colors.muted, fontSize: 10, fontWeight: '600' },
  miniScoreValue: { color: theme.colors.ink, fontSize: 11.5, fontWeight: '700', marginTop: 2 },
  evidenceList: { marginTop: 10, gap: 5 },
  evidenceLine: { color: theme.colors.muted, fontSize: 11.5, lineHeight: 17 },
  evidenceDim: { fontWeight: '700', color: theme.colors.ink },
  praise: { color: theme.colors.success, fontSize: 12.5, lineHeight: 19, marginTop: 10 },
  praiseLabel: { fontWeight: '700' },
  fixRow: { flexDirection: 'row', alignItems: 'flex-start', gap: 8, marginTop: 8 },
  severityTag: { borderRadius: 6, paddingHorizontal: 7, paddingVertical: 3 },
  severityTagText: { fontSize: 10.5, fontWeight: '700' },
  fixText: { flex: 1, color: theme.colors.ink, fontSize: 12.5, lineHeight: 19 },
  referenceBox: { backgroundColor: '#F6F7F9', borderRadius: 11, padding: 12, marginTop: 12 },
  referenceItem: { marginBottom: 8 },
  referenceText: { color: theme.colors.ink, fontSize: 12.5, lineHeight: 19 },
  referenceSource: { color: theme.colors.muted, fontSize: 10.5, marginTop: 3 },
  questionLabel: { color: theme.colors.primary, fontSize: 10.5, fontWeight: '700' },
  questionStem: { color: theme.colors.ink, fontSize: 13.5, fontWeight: '700', lineHeight: 19, marginTop: 5 },
  answerLabel: { color: theme.colors.muted, fontSize: 11, fontWeight: '700', marginTop: 12 },
  answer: { color: theme.colors.ink, fontSize: 12.5, lineHeight: 19, marginTop: 4 },
  followUpWrap: { borderLeftWidth: 2, borderColor: theme.colors.border, paddingLeft: 12, marginTop: 10 },
  followUp: { marginBottom: 10 },
  followUpStem: { color: theme.colors.ink, fontSize: 12.5, fontWeight: '600', lineHeight: 18, marginTop: 4 },
  suggestionBox: { backgroundColor: '#F6F7F9', borderRadius: 11, padding: 11, marginBottom: 8 },
  suggestionTitle: { color: theme.colors.ink, fontSize: 12.5, fontWeight: '700', marginBottom: 4 },
  briefBox: { flexDirection: 'row', alignItems: 'flex-start', gap: 8, backgroundColor: theme.colors.primarySoft, borderRadius: 12, padding: 12, marginBottom: 11 },
  briefText: { flex: 1, color: theme.colors.ink, fontSize: 12, lineHeight: 18 },
  pendingBox: { alignItems: 'center', gap: 11, paddingVertical: 40 },
  pendingTitle: { color: theme.colors.ink, fontSize: 14, fontWeight: '700' },
  pendingNote: { color: theme.colors.muted, fontSize: 11.5, lineHeight: 17, textAlign: 'center', paddingHorizontal: 20 },
  failed: { backgroundColor: theme.colors.surface, borderRadius: 16, borderWidth: 1, borderColor: theme.colors.border, padding: 16, gap: 8, marginBottom: 11 },
  failedTitle: { color: theme.colors.danger, fontSize: 14.5, fontWeight: '700' },
  body: { color: theme.colors.muted, fontSize: 12.5, lineHeight: 19 },
  muted: { color: theme.colors.muted },
  disclaimer: { color: theme.colors.muted, fontSize: 10, lineHeight: 15, textAlign: 'center', marginTop: 4 },
  loading: { alignItems: 'center', gap: 11, paddingVertical: 34 },
  errorBox: { padding: 12, backgroundColor: '#FEF3F2', borderRadius: 12, marginBottom: 12, gap: 6 },
  errorText: { color: theme.colors.danger, fontSize: 12, lineHeight: 18 },
});
