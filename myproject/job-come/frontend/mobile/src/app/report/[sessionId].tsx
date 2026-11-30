import { useCallback, useEffect, useState } from 'react';
import { ActivityIndicator, Pressable, ScrollView, StyleSheet, Text, View } from 'react-native';
import { router, useLocalSearchParams } from 'expo-router';
import { SafeAreaView } from 'react-native-safe-area-context';
import { getMockReport, retryMockReport, type MockReport } from '../../api/interviewApi';
import { theme } from '../../theme';

const DIMENSION_LABELS: Record<string, string> = {
  communication: '表达沟通', structure: '逻辑结构', relevance: '岗位相关', evidence: '事实依据', reflection: '复盘成长',
  clarity: '表达清晰', depth: '分析深度', ownership: '责任意识', result: '结果呈现',
};

export default function InterviewReportRoute() {
  const { sessionId } = useLocalSearchParams<{ sessionId: string }>();
  const [report, setReport] = useState<MockReport | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const load = useCallback(async () => {
    if (!sessionId) return;
    try { setReport(await getMockReport(sessionId)); setError(null); }
    catch (cause) { setError(cause instanceof Error ? cause.message : '暂时无法读取报告。'); }
  }, [sessionId]);

  useEffect(() => {
    const timer = setTimeout(() => { void load(); }, 0);
    return () => clearTimeout(timer);
  }, [load]);
  useEffect(() => {
    if (report?.status !== 'pending') return;
    const timer = setTimeout(() => { void load(); }, 5000);
    return () => clearTimeout(timer);
  }, [load, report?.status]);

  async function retry() {
    if (!sessionId) return;
    setBusy(true); setError(null);
    try { setReport(await retryMockReport(sessionId)); }
    catch (cause) { setError(cause instanceof Error ? cause.message : '重新生成报告失败。'); }
    finally { setBusy(false); }
  }

  return <SafeAreaView style={styles.safe} edges={['top']}><ScrollView contentContainerStyle={styles.content}>
    <Pressable accessibilityRole="button" onPress={() => router.back()} style={styles.back}><Text style={styles.backText}>‹  返回模拟面试</Text></Pressable>
    <Text style={styles.kicker}>YOUR PRACTICE REVIEW</Text><Text style={styles.title}>面试复盘</Text>
    {error ? <View accessibilityRole="alert" style={styles.errorBox}><Text style={styles.errorText}>{error}</Text><Pressable onPress={() => void load()}><Text style={styles.retryText}>重试读取</Text></Pressable></View> : null}
    {!report && !error ? <Loading text="正在读取报告…" /> : null}
    {report?.status === 'active' ? <Notice title="这场面试仍在进行" body="完成所有回答后，报告会开始生成。" /> : null}
    {report?.status === 'pending' ? <Loading text={report.message || '正在整理你的面试报告…'} /> : null}
    {report?.status === 'failed' ? <View style={styles.failed}><Text style={styles.failedTitle}>报告暂时没有生成</Text><Text style={styles.body}>{report.message || '请稍后重试。'}</Text>{report.can_retry ? <Pressable accessibilityRole="button" disabled={busy} onPress={() => void retry()} style={[styles.primaryButton, busy && styles.dim]}>{busy ? <ActivityIndicator color="#FFFFFF" /> : <Text style={styles.primaryButtonText}>重新生成报告</Text>}</Pressable> : null}</View> : null}
    {report?.status === 'ready' ? <>
      {report.summary ? <View style={styles.card}><Text style={styles.sectionTitle}>整体反馈</Text><Text style={styles.verdict}>{report.summary.verdict}</Text>{report.readiness ? <View style={styles.readiness}><Text style={styles.readinessLabel}>{report.readiness.label}</Text><Text style={styles.readinessStatement}>{report.readiness.statement}</Text></View> : null}</View> : null}
      <View style={styles.card}><Text style={styles.sectionTitle}>能力评分</Text><View style={styles.scores}>{Object.entries(report.overall).map(([key, value]) => <View key={key} style={styles.scoreRow}><Text style={styles.scoreLabel}>{DIMENSION_LABELS[key] ?? key}</Text><View style={styles.scoreTrack}><View style={[styles.scoreFill, { width: `${Math.max(0, Math.min(100, Number(value ?? 0) * 10))}%` }]} /></View><Text style={styles.scoreValue}>{value == null ? '—' : value.toFixed(1)}</Text></View>)}</View></View>
      {report.summary?.strengths.length ? <FeedbackList title="做得好的地方" items={report.summary.strengths.map((item) => item.text)} tone="success" /> : null}
      {report.summary?.priorities.length ? <FeedbackList title="下一步可以加强" items={report.summary.priorities.map((item) => item.text)} tone="primary" /> : null}
      {report.suggestions.length ? <View style={styles.card}><Text style={styles.sectionTitle}>练习建议</Text>{report.suggestions.map((item, index) => <View key={`${item.label}-${index}`} style={styles.suggestion}><Text style={styles.suggestionTitle}>{item.label} · {item.average.toFixed(1)}</Text><Text style={styles.body}>{item.practice}</Text></View>)}</View> : null}
      {!report.brief && report.questions.length ? <View style={styles.card}><Text style={styles.sectionTitle}>逐题回顾</Text>{report.questions.map((item, index) => <View key={item.question_id} style={styles.questionReview}><Text style={styles.questionLabel}>第 {index + 1} 题</Text><Text style={styles.questionStem}>{item.stem}</Text>{item.praise ? <Text style={styles.praise}>{item.praise}</Text> : null}{item.fixes.map((fix, fixIndex) => <Text key={`${item.question_id}-${fixIndex}`} style={styles.fix}>• {fix.text}</Text>)}</View>)}</View> : null}
      <Text style={styles.disclaimer}>报告仅用于练习复盘。分数由服务端基于本场回答生成。</Text>
    </> : null}
  </ScrollView></SafeAreaView>;
}

function Loading({ text }: { text: string }) { return <View style={styles.loading}><ActivityIndicator color={theme.colors.primary} /><Text style={styles.body}>{text}</Text></View>; }
function Notice({ title, body }: { title: string; body: string }) { return <View style={styles.card}><Text style={styles.sectionTitle}>{title}</Text><Text style={styles.body}>{body}</Text></View>; }
function FeedbackList({ title, items, tone }: { title: string; items: string[]; tone: 'success' | 'primary' }) { return <View style={styles.card}><Text style={styles.sectionTitle}>{title}</Text>{items.map((item, index) => <View key={`${title}-${index}`} style={styles.feedbackRow}><View style={[styles.bullet, tone === 'success' && styles.bulletSuccess]} /><Text style={styles.feedbackText}>{item}</Text></View>)}</View>; }

const styles = StyleSheet.create({
  safe: { flex: 1, backgroundColor: theme.colors.background }, content: { paddingHorizontal: 21, paddingTop: 10, paddingBottom: 32 }, back: { alignSelf: 'flex-start', paddingVertical: 8, paddingRight: 12, marginBottom: 13 }, backText: { color: theme.colors.primary, fontSize: 13, fontWeight: '700' }, kicker: { color: theme.colors.primary, fontSize: 10, fontWeight: '800', letterSpacing: 1.8 }, title: { color: theme.colors.ink, fontSize: 28, fontWeight: '700', marginTop: 8, marginBottom: 18 },
  card: { backgroundColor: theme.colors.surface, borderWidth: 1, borderColor: theme.colors.border, borderRadius: 18, padding: 16, marginBottom: 11 }, sectionTitle: { color: theme.colors.ink, fontSize: 15, fontWeight: '700', marginBottom: 10 }, verdict: { color: theme.colors.ink, fontSize: 14, lineHeight: 22 }, readiness: { backgroundColor: theme.colors.primarySoft, borderRadius: 12, padding: 12, marginTop: 13 }, readinessLabel: { color: theme.colors.primary, fontSize: 12, fontWeight: '700' }, readinessStatement: { color: theme.colors.ink, fontSize: 12, lineHeight: 18, marginTop: 5 }, scores: { gap: 12 }, scoreRow: { flexDirection: 'row', alignItems: 'center', gap: 9 }, scoreLabel: { width: 65, color: theme.colors.muted, fontSize: 10 }, scoreTrack: { flex: 1, height: 6, backgroundColor: '#EEF0F5', borderRadius: 4, overflow: 'hidden' }, scoreFill: { height: 6, backgroundColor: theme.colors.primary, borderRadius: 4 }, scoreValue: { width: 27, color: theme.colors.ink, fontSize: 11, fontWeight: '700', textAlign: 'right' },
  feedbackRow: { flexDirection: 'row', alignItems: 'flex-start', gap: 9, marginTop: 7 }, bullet: { width: 7, height: 7, borderRadius: 4, backgroundColor: theme.colors.primary, marginTop: 6 }, bulletSuccess: { backgroundColor: theme.colors.success }, feedbackText: { flex: 1, color: theme.colors.ink, fontSize: 12, lineHeight: 19 }, suggestion: { borderTopWidth: 1, borderTopColor: theme.colors.border, paddingTop: 11, marginTop: 8 }, suggestionTitle: { color: theme.colors.ink, fontSize: 12, fontWeight: '700', marginBottom: 4 }, questionReview: { borderTopWidth: 1, borderTopColor: theme.colors.border, paddingTop: 12, marginTop: 10 }, questionLabel: { color: theme.colors.primary, fontSize: 10, fontWeight: '700' }, questionStem: { color: theme.colors.ink, fontSize: 13, lineHeight: 19, fontWeight: '700', marginTop: 5 }, praise: { color: theme.colors.success, fontSize: 12, lineHeight: 18, marginTop: 8 }, fix: { color: theme.colors.muted, fontSize: 11, lineHeight: 17, marginTop: 5 }, disclaimer: { color: theme.colors.muted, fontSize: 10, lineHeight: 15, textAlign: 'center', marginTop: 5 },
  loading: { alignItems: 'center', gap: 11, paddingVertical: 34 }, body: { color: theme.colors.muted, fontSize: 12, lineHeight: 19 }, failed: { backgroundColor: theme.colors.surface, borderRadius: 18, borderWidth: 1, borderColor: theme.colors.border, padding: 17 }, failedTitle: { color: theme.colors.danger, fontSize: 15, fontWeight: '700', marginBottom: 6 }, primaryButton: { minHeight: 46, alignItems: 'center', justifyContent: 'center', backgroundColor: theme.colors.primary, borderRadius: 12, marginTop: 13 }, primaryButtonText: { color: '#FFFFFF', fontSize: 12, fontWeight: '700' }, dim: { opacity: 0.6 }, errorBox: { backgroundColor: '#FEF3F2', borderRadius: 12, padding: 12 }, errorText: { color: theme.colors.danger, fontSize: 12, lineHeight: 18 }, retryText: { color: theme.colors.danger, fontSize: 12, fontWeight: '700', marginTop: 8 },
});
