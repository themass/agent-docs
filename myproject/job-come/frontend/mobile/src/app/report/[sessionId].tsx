import { useCallback, useEffect, useRef, useState } from 'react';
import { ActivityIndicator, Pressable, ScrollView, StyleSheet, Text, View } from 'react-native';
import { router, useLocalSearchParams } from 'expo-router';
import { Ionicons } from '@expo/vector-icons';
import { SafeAreaView } from 'react-native-safe-area-context';
import { Button, Text as PaperText } from 'react-native-paper';
import { ApiError } from '../../api/client';
import { getMockReport, retryMockReport, type MockReport, type MockReportQuestion } from '../../api/interviewApi';
import { nextPoll, START, type PollStop, type PollState } from '../../profile/reportPoll';
import { theme } from '../../theme';

/** The five dimensions the server actually scores (schemas/coach.py). The old mobile page had
 * invented extra labels (clarity/depth/ownership/result/evidence) that the server never sends,
 * so a null dimension rendered under a name nobody would recognise. */
const DIMENSION_LABELS: Record<string, string> = {
  structure: '结构', relevance: '相关性', depth: '深度', communication: '表达', reflection: '反思',
};

const STYLE_LABELS: Record<string, string> = {
  gentle: '温和引导', standard: '标准', pressure: '压力', deep: '业务深挖',
};

const ENDED_LABELS: Record<string, string> = {
  completed: '正常结束', user_ended: '提前结束', timeout: '未完成结束', superseded: '被新一轮取代',
};

const SEVERITY_LABELS: Record<string, { text: string; color: string; bg: string }> = {
  must: { text: '必须修正', color: theme.colors.danger, bg: '#FEF3F2' },
  suggest: { text: '建议', color: theme.colors.warning, bg: '#FFF4E5' },
  nit: { text: '细节', color: theme.colors.muted, bg: '#F1F3F9' },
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
  const [report, setReport] = useState<MockReport | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [pollStopped, setPollStopped] = useState<PollStop | null>(null);
  const pollState = useRef<PollState>(START);

  const load = useCallback(async () => {
    if (!sessionId) return;
    try { setReport(await getMockReport(sessionId)); setError(null); }
    catch (cause) { setError(cause instanceof Error ? cause.message : '暂时无法读取报告。'); }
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
    setPollStopped(null);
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
    catch (cause) { setError(cause instanceof Error ? cause.message : '重新生成报告失败。'); }
    finally { setBusy(false); }
  }

  return (
    <SafeAreaView style={styles.safe} edges={['top']}>
      <View style={styles.header}>
        <Pressable accessibilityRole="button" onPress={() => router.back()} hitSlop={12} style={styles.back}>
          <Ionicons name="chevron-back" size={22} color={theme.colors.ink} />
        </Pressable>
        <Text style={styles.headerTitle}>面试复盘</Text>
      </View>
      <ScrollView contentContainerStyle={styles.content}>
        <Text style={styles.subTitle}>本报告由独立评审根据你的原始回答评出，面试官没有参与打分。</Text>
        {error ? <View style={styles.errorBox}><Text style={styles.errorText}>{error}</Text><Button mode="text" onPress={() => void load()}>重试读取</Button></View> : null}
        {!report && !error ? <Loading text="正在读取报告…" /> : null}

        {report?.status === 'active' ? <Notice title="这场面试仍在进行" body="完成所有回答后，报告会开始生成。" /> : null}

        {report?.status === 'pending' ? (
          <View style={styles.pendingBox}>
            <ActivityIndicator color={theme.colors.primary} />
            <Text style={styles.pendingTitle}>{report.message || '评审进行中'}</Text>
            {pollStopped === 'rejected' ? <Text style={styles.pendingNote}>没法再读取这份报告了，可能是登录已过期。请重新登录后再来。</Text>
              : pollStopped === 'gave_up' ? <Text style={styles.pendingNote}>等了很久还没有结果，页面不再自动刷新，请稍后手动刷新。</Text>
              : <Text style={styles.pendingNote}>页面会自动刷新，你也可以先离开，稍后回来看。</Text>}
          </View>
        ) : null}

        {report?.status === 'failed' ? (
          <View style={styles.failed}>
            <Text style={styles.failedTitle}>报告没有生成出来</Text>
            <Text style={styles.body}>{report.message || '请稍后重试。'}</Text>
            {!report.can_retry ? <Text style={styles.pendingNote}>已经重试过多次，这份报告不能再重新生成了。</Text> : null}
            {report.can_retry ? <Button mode="contained" buttonColor={theme.colors.primary} loading={busy} onPress={() => void retry()}>{busy ? '正在提交…' : '重新生成'}</Button> : null}
          </View>
        ) : null}

        {report?.status === 'ready' ? <ReadyReport report={report} /> : null}
      </ScrollView>
    </SafeAreaView>
  );
}

function ReadyReport({ report }: { report: MockReport }) {
  return <>
    <View style={styles.metaRow}>
      <Text style={styles.meta}>面试官风格：{STYLE_LABELS[report.style ?? ''] ?? '标准'}</Text>
      <Text style={styles.meta}>· 结束方式：{report.ended_early ? '提前结束' : ENDED_LABELS[report.ended_reason ?? ''] ?? '—'}</Text>
      <Text style={styles.meta}>· 开始于 {formatDateTime(report.started_at)}</Text>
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
            <FeedbackList title="做得好的" items={report.summary?.strengths ?? []} tone="success" />
            <FeedbackList title="最该先改的" items={report.summary?.priorities ?? []} tone="primary" />
          </View>
        ) : null}
        {(report.checks.rejected_quotes ?? 0) > 0 ? (
          <Text style={styles.finePrint}>总评里有 {report.checks.rejected_quotes} 处引用找不到你的原话，已去掉引用，文字保留。</Text>
        ) : null}
        {report.needs_review ? (
          <Text style={styles.finePrint}>待复核：这份报告的分数与上一次的评审相差超过 2 分，两次结果都已保留。</Text>
        ) : null}
        <Text style={styles.finePrint}>这是对这一场模拟面试的读法，不是对真实面试结果的预测。</Text>
      </View>
    ) : null}

    {/* Five dimension scores. null renders as 「—」: no quotable words, no score. */}
    <View style={styles.card}>
      <Text style={styles.sectionTitle}>各维度得分</Text>
      <View style={styles.scoreGrid}>
        {Object.entries(DIMENSION_LABELS).map(([key, label]) => {
          const value = report.overall[key] ?? null;
          return (
            <View key={key} style={styles.scoreTile}>
              <Text style={styles.scoreTileLabel}>{label}</Text>
              <Text style={styles.scoreTileValue}>{value == null ? '—' : value}</Text>
              <View style={styles.scoreTrack}><View style={[styles.scoreFill, { width: `${Math.max(0, Math.min(100, Number(value ?? 0) * 10))}%` }]} /></View>
            </View>
          );
        })}
      </View>
      <Text style={styles.finePrint}>「—」表示这一维没有可引用的原话，没有计分，不计入均分。</Text>
      {(report.checks.rejected_evidence ?? 0) > 0 ? (
        <Text style={styles.finePrint}>有 {report.checks.rejected_evidence} 个评分因找不到你的原话作依据而未计入，显示为「无法判断」。</Text>
      ) : null}
      {(report.checks.pending_facts ?? 0) > 0 ? (
        <Text style={styles.finePrint}>有 {report.checks.pending_facts} 条参考事实在档案里找不到出处，已标为待补充。</Text>
      ) : null}
    </View>

    {report.trend && report.trend.first_five != null && report.trend.last_five != null ? (
      <View style={styles.card}>
        <Text style={styles.sectionTitle}>前后对比</Text>
        <Text style={styles.body}>
          前 5 题平均 {report.trend.first_five}，后 5 题平均 {report.trend.last_five}。
          <Text style={styles.muted}>
            {' '}
            {report.trend.last_five - report.trend.first_five >= 1 ? '越答越好。' : report.trend.last_five - report.trend.first_five <= -1 ? '后面的回答掉了下来。' : '前后基本持平。'}
          </Text>
        </Text>
      </View>
    ) : null}

    {report.coverage && report.coverage.total > 0 ? (
      <View style={styles.card}>
        <Text style={styles.sectionTitle}>必备项覆盖</Text>
        <Text style={styles.body}>岗位必备项 {report.coverage.total} 项：问到 {report.coverage.asked} 项，回答达标 {report.coverage.meet} 项。</Text>
      </View>
    ) : null}

    {report.suggestions.length > 0 ? (
      <View style={styles.card}>
        <Text style={styles.sectionTitle}>改进建议</Text>
        {report.suggestions.map((item) => (
          <View key={`${item.dimension}-${item.question_id ?? ''}`} style={styles.suggestionBox}>
            <Text style={styles.suggestionTitle}>{item.label}（均分 {item.average}）</Text>
            <Text style={styles.body}>练习：{item.practice}</Text>
          </View>
        ))}
      </View>
    ) : null}

    {report.brief ? (
      <View style={styles.briefBox}>
        <Ionicons name="information-circle-outline" size={16} color={theme.colors.primary} />
        <Text style={styles.briefText}>这是热身练习的简版复盘：给的是整体均分和建议。想看到逐题依据、追问和参考事实，去做一场完整的模拟面试。</Text>
      </View>
    ) : null}

    {report.questions.length > 0 ? (
      report.questions.map((item, index) => <QuestionBlock key={item.question_id} item={item} index={index} />)
    ) : null}

    <Text style={styles.disclaimer}>报告仅用于练习复盘。分数由服务端基于本场回答生成。</Text>
  </>;
}

function QuestionBlock({ item, index }: { item: MockReportQuestion; index: number }) {
  return (
    <View style={styles.card}>
      <Text style={styles.questionLabel}>第 {index + 1} 题</Text>
      <Text style={styles.questionStem}>{item.stem || '（题目已不可用）'}</Text>
      <Text style={styles.answerLabel}>你的回答</Text>
      <Text style={styles.answer}>{item.answer || (item.skipped ? '（已跳过）' : '（未作答）')}</Text>
      {(item.follow_ups ?? []).length > 0 ? (
        <View style={styles.followUpWrap}>
          {(item.follow_ups ?? []).map((follow) => (
            <View key={follow.question_id} style={styles.followUp}>
              <Text style={styles.answerLabel}>追问</Text>
              <Text style={styles.followUpStem}>{follow.stem}</Text>
              <Text style={styles.answer}>{follow.answer || '（未作答）'}</Text>
            </View>
          ))}
        </View>
      ) : null}
      <View style={styles.scoreGridCompact}>
        {Object.entries(DIMENSION_LABELS).map(([key, label]) => {
          const value = item.scores?.[key] ?? null;
          return (
            <View key={key} style={styles.miniScoreTile}>
              <Text style={styles.miniScoreLabel}>{label}</Text>
              <Text style={styles.miniScoreValue}>{value == null ? '无法判断' : value}</Text>
            </View>
          );
        })}
      </View>
      {Object.entries(item.evidence ?? {}).length > 0 ? (
        <View style={styles.evidenceList}>
          {Object.entries(item.evidence ?? {}).map(([key, quote]) => (
            <Text key={key} style={styles.evidenceLine}><Text style={styles.evidenceDim}>{DIMENSION_LABELS[key] ?? key}依据：</Text>「{quote}」</Text>
          ))}
        </View>
      ) : null}
      {item.praise ? <Text style={styles.praise}><Text style={styles.praiseLabel}>做得好：</Text>{item.praise}</Text> : null}
      {(item.fixes ?? []).length > 0 ? (
        <View>
          <Text style={styles.answerLabel}>修正</Text>
          {(item.fixes ?? []).map((fix, i) => {
            const severity = SEVERITY_LABELS[fix.severity] ?? SEVERITY_LABELS.nit;
            return (
              <View key={`${fix.severity}-${i}`} style={styles.fixRow}>
                <View style={[styles.severityTag, { backgroundColor: severity.bg }]}>
                  <Text style={[styles.severityTagText, { color: severity.color }]}>{severity.text}</Text>
                </View>
                <Text style={styles.fixText}>{fix.text}</Text>
              </View>
            );
          })}
        </View>
      ) : null}
      {(item.reference ?? []).length > 0 ? (
        <View style={styles.referenceBox}>
          <Text style={styles.answerLabel}>合理答案（基于你的档案，仅供参考，不是标准答案）</Text>
          {(item.reference ?? []).map((fact, i) => (
            <View key={`${fact.text}-${i}`} style={styles.referenceItem}>
              <Text style={styles.referenceText}>{fact.text}</Text>
              <Text style={styles.referenceSource}>{fact.status === 'sourced' ? `出处：${fact.source ?? '档案'}` : '待补充：档案中没有依据'}</Text>
            </View>
          ))}
        </View>
      ) : null}
    </View>
  );
}

function FeedbackList({ title, items, tone }: { title: string; items: { text: string; quote: string | null }[]; tone: 'success' | 'primary' }) {
  if (items.length === 0) return null;
  return (
    <View style={styles.feedbackCol}>
      <Text style={styles.feedbackTitle}>{title}</Text>
      {items.map((item, index) => (
        <View key={`${item.text}-${index}`} style={styles.feedbackRow}>
          <View style={[styles.bullet, tone === 'success' && styles.bulletSuccess]} />
          <View style={styles.feedbackCopy}>
            <Text style={styles.feedbackText}>{index + 1}. {item.text}</Text>
            {item.quote ? <Text style={styles.feedbackQuote}>你说过：「{item.quote}」</Text> : null}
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
