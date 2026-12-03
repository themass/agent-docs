import { useCallback, useEffect, useRef, useState } from 'react';
import { ActivityIndicator, Pressable, ScrollView, StyleSheet, Text, View } from 'react-native';
import { Stack, useLocalSearchParams } from 'expo-router';
import { Ionicons } from '@expo/vector-icons';
import { WebView } from 'react-native-webview';
import { DownloadTask, File, Paths } from 'expo-file-system';
import * as Sharing from 'expo-sharing';
import * as Haptics from 'expo-haptics';
import { getProfile, type Profile } from '../../api/profileApi';
import { getMembership, type Membership } from '../../api/membershipApi';
import {
  exportProfile, getExportJob, PREVIEW_STAGES, REVIEW_STAGES, streamElevatePreview,
  streamExportReview, type ElevationLevel, type ElevatePreview, type ElevationEntry,
  type ExportFormat, type PreviewProgress, type QualityReview, type ResumeTrack, type ReviewProgress,
} from '../../api/resumeApi';
import { useAuth } from '../../auth/AuthProvider';
import { theme } from '../../theme';

const LEVELS: { key: ElevationLevel; label: string; note: string }[] = [
  { key: 'conservative', label: '保守', note: '只用档案里已有的事实，不改口径' },
  { key: 'standard', label: '标准', note: '重述成果，补齐结构与量化表达' },
  { key: 'elevated', label: '拔高', note: '按目标岗位关键词强化定位与影响' },
];

/** Stable technique ids from `services/elevation_techniques.py`. */
const TECHNIQUE_LABELS: Record<string, string> = {
  quantified: '补量化', outcome: '加结果', ownership: '强化主导性', object: '明确对象',
  jd_aligned: '对齐岗位', tightened: '精简表达', expanded: '补充细节',
};

/** Past this the user should suspect a stuck stream instead of waiting blindly; the server's
 * long-operation heartbeat keeps a healthy connection alive well under this mark. */
const SLOW_HINT_SECONDS = 255;

type ReviewState =
  | { kind: 'idle' }
  | { kind: 'running'; progress: ReviewProgress; target: ExportFormat }
  | { kind: 'done'; review: QualityReview; target: ExportFormat }
  | { kind: 'error'; message: string; target: ExportFormat };

/**
 * Generate the elevated resume, inspect what changed, review it before the download claims
 * quota, and download PDF/Word. The preview costs nothing; only the export consumes the free
 * account's single lifetime download, so the membership read happens up front and gates the
 * download buttons - never the preview.
 */
export default function ResumeElevateRoute() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const { activeProfileId } = useAuth();
  const profileId = id ?? activeProfileId ?? '';

  const [profile, setProfile] = useState<Profile | null>(null);
  const [level, setLevel] = useState<ElevationLevel>('elevated');
  const [locale, setLocale] = useState<ResumeTrack>('zh-CN');
  const [progress, setProgress] = useState<PreviewProgress>({});
  const [running, setRunning] = useState(false);
  const [elapsed, setElapsed] = useState(0);
  const [preview, setPreview] = useState<ElevatePreview | null>(null);
  const [view, setView] = useState<'rendered' | 'diff'>('rendered');
  const [error, setError] = useState<string | null>(null);
  const [membership, setMembership] = useState<Membership | null>(null);
  const [review, setReview] = useState<ReviewState>({ kind: 'idle' });
  const [exportState, setExportState] = useState<{ busy: boolean; format: ExportFormat | null; message: string | null; fileUri: string | null; fileName: string | null }>({ busy: false, format: null, message: null, fileUri: null, fileName: null });
  const abort = useRef<AbortController | null>(null);
  const reviewAbort = useRef<AbortController | null>(null);

  useEffect(() => {
    if (!profileId) return;
    void getProfile(profileId).then(setProfile).catch((cause: unknown) => setError(cause instanceof Error ? cause.message : '暂时无法读取档案。'));
  }, [profileId]);

  // The download gate is read once here: previews are free, the export is what claims the
  // free tier's single lifetime download, and the user must know which before tapping.
  useEffect(() => {
    getMembership().then(setMembership).catch(() => setMembership(null));
  }, []);

  useEffect(() => () => { abort.current?.abort(); reviewAbort.current?.abort(); }, []);

  // Elapsed ticker: a spinner that lies about where a long job stands is how users end up
  // killing a request that was nearly done. The stage list says what; the clock says how long.
  // The reset happens where `running` flips to true (the callers), not in the effect body, so
  // the effect only starts and stops a timer.
  useEffect(() => {
    if (!running) return;
    const timer = setInterval(() => setElapsed((value) => value + 1), 1000);
    return () => clearInterval(timer);
  }, [running]);

  const generate = useCallback(async (force: boolean) => {
    if (!profileId) return;
    abort.current?.abort();
    const controller = new AbortController();
    abort.current = controller;
    setRunning(true); setElapsed(0); setError(null); setProgress({}); setReview({ kind: 'idle' });
    setExportState({ busy: false, format: null, message: null, fileUri: null, fileName: null });
    try {
      const result = await streamElevatePreview(profileId, { elevationLevel: level, locale, force, onProgress: setProgress, signal: controller.signal });
      setPreview(result);
      await Haptics.notificationAsync(Haptics.NotificationFeedbackType.Success);
    } catch (cause) {
      if (controller.signal.aborted) return;
      setError(cause instanceof Error ? cause.message : '优化失败，请稍后再试。');
      await Haptics.notificationAsync(Haptics.NotificationFeedbackType.Error);
    } finally { setRunning(false); }
  }, [profileId, level, locale]);

  function stopGeneration() {
    abort.current?.abort();
    setRunning(false);
    setExportState((state) => ({ ...state, message: '已停止本次生成，可以重试。' }));
  }

  const canDownload = membership === null || membership.unlimited_download || membership.free_download_available;

  async function download(format: ExportFormat) {
    if (!profileId || exportState.busy) return;
    setExportState({ busy: true, format, message: null, fileUri: null, fileName: null });
    try {
      let job = await exportProfile(profileId, { format, locale, elevationLevel: level, draftId: preview?.draft.id ?? null });
      for (let round = 0; (job.status === 'pending' || job.status === 'processing') && round < 40; round += 1) {
        await new Promise((resolve) => setTimeout(resolve, 1500));
        job = await getExportJob(job.id);
      }
      if (job.status !== 'done' || !job.download_url) throw new Error(job.error_message || '导出未完成，请稍后重试。');
      const safeName = (profile?.payload.contact.name || 'resume').replace(/[^\p{L}\p{N}]+/gu, '').slice(0, 24) || 'resume';
      const fileName = `JobCome-${safeName}-${level}.${format}`;
      const target = new File(Paths.cache, fileName);
      const task = new DownloadTask(job.download_url, target);
      const saved = await task.downloadAsync();
      if (!saved) throw new Error('下载中断，请重试。');
      setExportState({ busy: false, format, message: null, fileUri: saved.uri, fileName });
      await Haptics.notificationAsync(Haptics.NotificationFeedbackType.Success);
    } catch (cause) {
      setExportState({ busy: false, format, message: cause instanceof Error ? cause.message : '导出失败，请重试。', fileUri: null, fileName: null });
      await Haptics.notificationAsync(Haptics.NotificationFeedbackType.Error);
    }
  }

  /** The review that runs before a download claims quota. It is free; only its verdict is what
   * the user sees between "tap download" and "file in hand". */
  async function startReview(format: ExportFormat) {
    if (!profileId || exportState.busy) return;
    reviewAbort.current?.abort();
    const controller = new AbortController();
    reviewAbort.current = controller;
    setReview({ kind: 'running', progress: {}, target: format });
    try {
      const reviewResult = await streamExportReview(profileId, {
        elevationLevel: level, locale, draftId: preview?.draft.id ?? null,
        onProgress: (progress: ReviewProgress) => setReview({ kind: 'running', progress, target: format }),
        signal: controller.signal,
      });
      setReview({ kind: 'done', review: reviewResult, target: format });
    } catch (cause) {
      if (controller.signal.aborted) return;
      setReview({ kind: 'error', message: cause instanceof Error ? cause.message : '质检失败，可以直接下载。', target: format });
    }
  }

  async function share() {
    if (!exportState.fileUri) return;
    if (!(await Sharing.isAvailableAsync())) { setExportState((s) => ({ ...s, message: '这台设备暂时无法分享文件。' })); return; }
    await Sharing.shareAsync(exportState.fileUri, { dialogTitle: exportState.fileName ?? '简历' });
  }

  return <>
    <Stack.Screen options={{ headerShown: true, title: '优化简历', headerBackTitle: '返回' }} />
    <ScrollView style={styles.flex} contentContainerStyle={styles.content}>
      {!profileId ? <Notice text="请先选择一个简历档案。" /> : null}
      <View style={styles.card}>
        <Text style={styles.cardTitle}>拔高档位</Text>
        <View style={styles.chips}>
          {LEVELS.map((item) => {
            const selected = level === item.key;
            return <Pressable key={item.key} accessibilityRole="button" accessibilityState={{ selected }} onPress={() => setLevel(item.key)} style={[styles.chip, selected && styles.chipSelected]}>
              <Text style={[styles.chipLabel, selected && styles.chipLabelSelected]}>{item.label}</Text>
            </Pressable>;
          })}
        </View>
        <Text style={styles.levelNote}>{LEVELS.find((l) => l.key === level)?.note}</Text>
        <Text style={styles.cardTitle}>投递语言</Text>
        <View style={styles.chips}>
          {([{ key: 'zh-CN', label: '中文' }, { key: 'en-US', label: 'English' }, { key: 'zh-en', label: '中英混合' }] as { key: ResumeTrack; label: string }[]).map((item) => {
            const selected = locale === item.key;
            return <Pressable key={item.key} accessibilityRole="button" accessibilityState={{ selected }} onPress={() => setLocale(item.key)} style={[styles.chip, selected && styles.chipSelected]}>
              <Text style={[styles.chipLabel, selected && styles.chipLabelSelected]}>{item.label}</Text>
            </Pressable>;
          })}
        </View>
        {preview?.draft.draft_behind_profile ? (
          <View style={styles.staleBanner}><Ionicons name="warning-outline" size={16} color={theme.colors.warning} /><Text style={styles.staleText}>档案在生成后又改过，下载前建议点「重新生成优化稿」。</Text></View>
        ) : null}
        <Pressable accessibilityRole="button" disabled={running || !profileId} onPress={() => void generate(false)} style={[styles.primary, (running || !profileId) && styles.dim]}>
          {running ? <ActivityIndicator color="#FFFFFF" /> : <Text style={styles.primaryText}>{preview ? '重新生成优化稿' : '生成优化稿'}</Text>}
        </Pressable>
        {preview ? <Pressable accessibilityRole="button" disabled={running} onPress={() => void generate(true)} style={styles.secondary}><Text style={styles.secondaryText}>忽略缓存，按当前档案重来</Text></Pressable> : null}
      </View>

      {running ? <View style={styles.card}>
        <View style={styles.progressHead}><Text style={styles.cardTitle}>正在优化</Text><Text style={styles.elapsed}>{elapsed}s</Text></View>
        {PREVIEW_STAGES.map((stage) => {
          const state = progress[stage.id];
          return <View key={stage.id} style={styles.stageRow}>
            <Text style={[styles.stageDot, state === 'done' && styles.stageDotDone, state === 'running' && styles.stageDotRunning]}>{state === 'done' ? '✓' : state === 'running' ? '●' : '○'}</Text>
            <Text style={[styles.stageLabel, state === 'done' && styles.stageLabelDone]}>{stage.label}</Text>
          </View>;
        })}
        {elapsed >= SLOW_HINT_SECONDS ? (
          <View style={styles.slowHint}>
            <Text style={styles.slowHintText}>已经等了 {Math.floor(elapsed / 60)} 分 {elapsed % 60} 秒。生成通常需要 1–3 分钟；如果一直停在这里，可以停止后重试。</Text>
            <Pressable accessibilityRole="button" onPress={stopGeneration} style={styles.slowHintButton}><Text style={styles.slowHintButtonText}>停止并返回选项</Text></Pressable>
          </View>
        ) : null}
      </View> : null}

      {error ? <Notice text={error} /> : null}

      {preview ? <>
        <View style={styles.viewTabs}>
          <Pressable accessibilityRole="button" accessibilityState={{ selected: view === 'rendered' }} onPress={() => setView('rendered')} style={[styles.viewTab, view === 'rendered' && styles.viewTabSelected]}>
            <Text style={[styles.viewTabLabel, view === 'rendered' && styles.viewTabLabelSelected]}>简历预览</Text>
          </Pressable>
          <Pressable accessibilityRole="button" accessibilityState={{ selected: view === 'diff' }} onPress={() => setView('diff')} style={[styles.viewTab, view === 'diff' && styles.viewTabSelected]}>
            <Text style={[styles.viewTabLabel, view === 'diff' && styles.viewTabLabelSelected]}>改了哪些（{preview.draft.elevation_map?.length ?? 0}）</Text>
          </Pressable>
        </View>

        {view === 'rendered' ? <View style={styles.previewCard}>
          <Text style={styles.previewHint}>这是 PDF/Word 使用的真实排版，可上下滑动。预览不消耗下载额度。</Text>
          <View style={styles.webWrap}><WebView originWhitelist={['*']} source={{ html: preview.html }} style={styles.web} javaScriptEnabled={false} scrollEnabled /></View>
        </View> : null}

        {view === 'diff' ? <View style={styles.card}>
          {(preview.draft.elevation_map ?? []).length === 0 ? <Text style={styles.muted}>这一版没有逐条改写（保守档通常如此），内容以简历预览为准。</Text> : (preview.draft.elevation_map ?? []).map((entry, index) => (
            <DiffEntry key={`${entry.field_path}-${index}`} entry={entry} />
          ))}
        </View> : null}

        <View style={styles.card}>
          <Text style={styles.cardTitle}>下载简历</Text>
          {canDownload ? <Text style={styles.quotaNote}>{membership?.tier === 'free' ? '免费账号包含一次下载，下载前会先跑质检。' : '下载前会先跑质检，质检免费。'}</Text> : (
            <View style={styles.quotaBanner}><Ionicons name="lock-closed-outline" size={16} color={theme.colors.warning} /><Text style={styles.quotaBannerText}>免费账号的下载额度已用完。预览不受影响；导出文件需要开通会员。</Text></View>
          )}
          <View style={styles.downloadRow}>
            <Pressable accessibilityRole="button" disabled={exportState.busy || !canDownload} onPress={() => void startReview('pdf')} style={[styles.downloadBtn, (exportState.busy || !canDownload) && styles.dim]}>
              <Text style={styles.downloadText}>{review.kind === 'running' && review.target === 'pdf' ? '质检中…' : '质检并下载 PDF'}</Text>
            </Pressable>
            <Pressable accessibilityRole="button" disabled={exportState.busy || !canDownload} onPress={() => void startReview('docx')} style={[styles.downloadBtn, (exportState.busy || !canDownload) && styles.dim]}>
              <Text style={styles.downloadText}>{review.kind === 'running' && review.target === 'docx' ? '质检中…' : '质检并下载 Word'}</Text>
            </Pressable>
          </View>

          {review.kind === 'running' ? <View style={styles.reviewBlock}>
            {REVIEW_STAGES.map((stage) => {
              const state = review.progress[stage.id];
              return <View key={stage.id} style={styles.stageRow}>
                <Text style={[styles.stageDot, state === 'done' && styles.stageDotDone, state === 'running' && styles.stageDotRunning, state === 'unavailable' && styles.stageDotUnavailable]}>{state === 'done' ? '✓' : state === 'running' ? '●' : state === 'unavailable' ? '!' : '○'}</Text>
                <Text style={[styles.stageLabel, state === 'done' && styles.stageLabelDone]}>{state === 'unavailable' ? `${stage.label}（服务暂不可用，跳过）` : stage.label}</Text>
              </View>;
            })}
          </View> : null}

          {review.kind === 'error' ? <Text style={styles.downloadError}>{review.message}</Text> : null}

          {review.kind === 'done' ? <ReviewResultBlock review={review.review} target={review.target} download={download} exportBusy={exportState.busy} exportFormat={exportState.format} /> : null}

          {exportState.message ? <Text style={styles.downloadError}>{exportState.message}</Text> : null}
          {exportState.fileUri ? <Pressable accessibilityRole="button" onPress={() => void share()} style={styles.shareBtn}><Text style={styles.shareText}>打开或分享 {exportState.fileName}</Text></Pressable> : null}
        </View>
      </> : null}
    </ScrollView>
  </>;
}

/** The verdict after the pre-download review. A failed review does not hide the download -
 * it names what is wrong and lets the user decide; an unavailable reviewer is shown as such,
 * never dressed up as a pass. Dropped career facts are shown even on a pass, because "did it
 * keep my career" is the question users actually check. */
function ReviewResultBlock({ review: result, target, download, exportBusy, exportFormat }: {
  review: QualityReview;
  target: ExportFormat;
  download: (format: ExportFormat) => Promise<void>;
  exportBusy: boolean;
  exportFormat: ExportFormat | null;
}) {
  const failed = result.status === 'failed';
  const label = target === 'pdf' ? 'PDF' : 'Word';
  return (
    <View style={styles.reviewBlock}>
      <View style={styles.verdictRow}>
        <View style={[styles.verdictPill, result.status === 'passed' && styles.verdictPassed, failed && styles.verdictFailed, result.status === 'unavailable' && styles.verdictUnavailable]}>
          <Text style={styles.verdictText}>{result.status === 'passed' ? '质检通过' : failed ? '质检未通过' : '质检服务暂不可用'}</Text>
        </View>
        {result.coverage && result.coverage.ratio < 1 ? <Text style={styles.coverageNote}>覆盖了 {result.coverage.covered}/{result.coverage.source_highlights} 条原始要点</Text> : null}
      </View>
      {result.coverage && (result.coverage.dropped ?? []).length > 0 ? (
        <View style={styles.droppedBox}>
          <Text style={styles.droppedTitle}>以下内容没有进这版简历：</Text>
          {(result.coverage.dropped ?? []).map((item, i) => <Text key={i} style={styles.droppedItem}>· {item.text}</Text>)}
        </View>
      ) : null}
      {(result.issues ?? []).length > 0 ? <View style={styles.issueList}>
        {(result.issues ?? []).map((issue, i) => (
          <View key={i} style={styles.issueRow}>
            <Text style={[styles.severityTag, issue.severity === 'must' && styles.severityMust, issue.severity === 'suggest' && styles.severitySuggest]}>{issue.severity === 'must' ? '必改' : issue.severity === 'suggest' ? '建议' : '细节'}</Text>
            <Text style={styles.issueText}>{issue.message}</Text>
          </View>
        ))}
      </View> : null}
      {result.notes?.length ? <Text style={styles.muted}>{result.notes.join(' ')}</Text> : null}
      <View style={styles.downloadRow}>
        <Pressable accessibilityRole="button" disabled={exportBusy} onPress={() => void download(target)} style={[styles.downloadBtn, exportBusy && styles.dim]}>
          <Text style={styles.downloadText}>{exportBusy && exportFormat === target ? '正在生成文件…' : failed ? `忽略质检问题，下载 ${label}` : `下载 ${label}`}</Text>
        </Pressable>
      </View>
    </View>
  );
}

/** One rewrite: the user's own words, the new words, and what kind of move it was.
 * `needs_defense` marks a claim the user must be ready to back up in an interview. */
function DiffEntry({ entry }: { entry: ElevationEntry }) {
  return (
    <View style={styles.diffItem}>
      <Text style={styles.diffPath}>{entry.field_path}</Text>
      <View style={styles.diffColumn}>
        <Text style={styles.diffFromLabel}>你的原文</Text>
        <Text style={styles.diffFrom}>{entry.source_text}</Text>
      </View>
      <View style={styles.diffArrow}><Ionicons name="arrow-down" size={14} color={theme.colors.muted} /></View>
      <View style={styles.diffColumn}>
        <Text style={styles.diffToLabel}>改写后</Text>
        <Text style={styles.diffTo}>{entry.written_text}</Text>
      </View>
      <View style={styles.diffBadges}>
        {(entry.techniques ?? []).map((id) => (
          <View key={id} style={styles.techniqueBadge}><Text style={styles.techniqueBadgeText}>{TECHNIQUE_LABELS[id] ?? id}</Text></View>
        ))}
      </View>
      {entry.needs_defense ? <View style={styles.defenseNote}><Ionicons name="warning-outline" size={14} color={theme.colors.warning} /><Text style={styles.defenseText}>面试里要能撑住这个说法，想不清楚就改回原文。</Text></View> : null}
    </View>
  );
}

function Notice({ text }: { text: string }) {
  return <View style={styles.notice}><Text style={styles.noticeText}>{text}</Text></View>;
}

const styles = StyleSheet.create({
  flex: { flex: 1, backgroundColor: theme.colors.background },
  content: { padding: 20, paddingBottom: 44 },
  card: { backgroundColor: theme.colors.surface, borderWidth: 1, borderColor: theme.colors.border, borderRadius: 18, padding: 17, marginBottom: 14 },
  cardTitle: { color: theme.colors.ink, fontSize: 15, fontWeight: '700', marginBottom: 9 },
  chips: { flexDirection: 'row', gap: 8, flexWrap: 'wrap' },
  chip: { paddingHorizontal: 15, paddingVertical: 9, borderWidth: 1, borderColor: theme.colors.border, borderRadius: 11, backgroundColor: theme.colors.background },
  chipSelected: { borderColor: theme.colors.primary, backgroundColor: theme.colors.primary },
  chipLabel: { color: theme.colors.ink, fontSize: 13, fontWeight: '600' }, chipLabelSelected: { color: '#FFFFFF' },
  levelNote: { color: theme.colors.muted, fontSize: 12, lineHeight: 18, marginTop: 9 },
  staleBanner: { flexDirection: 'row', alignItems: 'center', gap: 8, backgroundColor: '#FFF4E5', borderRadius: 11, padding: 11, marginTop: 12 },
  staleText: { flex: 1, color: '#7A4E00', fontSize: 12, lineHeight: 17 },
  primary: { minHeight: 48, alignItems: 'center', justifyContent: 'center', backgroundColor: theme.colors.primary, borderRadius: 12, marginTop: 15 },
  primaryText: { color: '#FFFFFF', fontSize: 14, fontWeight: '700' }, dim: { opacity: 0.55 },
  secondary: { minHeight: 44, alignItems: 'center', justifyContent: 'center', borderWidth: 1, borderColor: theme.colors.primary, borderRadius: 12, marginTop: 10 },
  secondaryText: { color: theme.colors.primary, fontSize: 13, fontWeight: '700' },
  progressHead: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'baseline' },
  elapsed: { color: theme.colors.muted, fontSize: 12, fontVariant: ['tabular-nums'] },
  stageRow: { flexDirection: 'row', alignItems: 'center', gap: 10, paddingVertical: 6 },
  stageDot: { color: theme.colors.muted, fontSize: 13, width: 16, textAlign: 'center' },
  stageDotRunning: { color: theme.colors.primary }, stageDotDone: { color: theme.colors.success }, stageDotUnavailable: { color: theme.colors.warning },
  stageLabel: { color: theme.colors.muted, fontSize: 13, flex: 1 }, stageLabelDone: { color: theme.colors.ink },
  slowHint: { backgroundColor: '#FEF3F2', borderRadius: 12, padding: 13, marginTop: 10 },
  slowHintText: { color: '#7A271A', fontSize: 12, lineHeight: 18 },
  slowHintButton: { alignSelf: 'flex-start', marginTop: 9, paddingVertical: 5 },
  slowHintButtonText: { color: theme.colors.danger, fontSize: 12, fontWeight: '700' },
  notice: { backgroundColor: '#FEF3F2', borderRadius: 12, padding: 12, marginBottom: 14 },
  noticeText: { color: theme.colors.danger, fontSize: 12, lineHeight: 18 },
  viewTabs: { flexDirection: 'row', gap: 8, marginBottom: 12 },
  viewTab: { flex: 1, alignItems: 'center', paddingVertical: 10, borderRadius: 12, borderWidth: 1, borderColor: theme.colors.border, backgroundColor: theme.colors.surface },
  viewTabSelected: { borderColor: theme.colors.primary, backgroundColor: theme.colors.primarySoft },
  viewTabLabel: { color: theme.colors.muted, fontSize: 13, fontWeight: '600' }, viewTabLabelSelected: { color: theme.colors.primary },
  previewCard: { backgroundColor: theme.colors.surface, borderWidth: 1, borderColor: theme.colors.border, borderRadius: 18, padding: 12, marginBottom: 14 },
  previewHint: { color: theme.colors.muted, fontSize: 12, lineHeight: 18, marginBottom: 10 },
  webWrap: { borderWidth: 1, borderColor: theme.colors.border, borderRadius: 10, overflow: 'hidden', height: 520, backgroundColor: '#FFFFFF' },
  web: { flex: 1, backgroundColor: '#FFFFFF' },
  diffItem: { borderTopWidth: 1, borderTopColor: theme.colors.border, paddingTop: 12, marginBottom: 12 },
  diffPath: { color: theme.colors.muted, fontSize: 10.5, marginBottom: 6 },
  diffColumn: { gap: 3 },
  diffFromLabel: { color: theme.colors.muted, fontSize: 10, fontWeight: '700' },
  diffFrom: { color: theme.colors.muted, fontSize: 12.5, lineHeight: 19, backgroundColor: '#F6F7F9', borderRadius: 8, padding: 8 },
  diffArrow: { alignItems: 'center', paddingVertical: 4 },
  diffToLabel: { color: theme.colors.primary, fontSize: 10, fontWeight: '700' },
  diffTo: { color: theme.colors.ink, fontSize: 12.5, lineHeight: 19 },
  diffBadges: { flexDirection: 'row', gap: 6, flexWrap: 'wrap', marginTop: 7 },
  techniqueBadge: { backgroundColor: theme.colors.primarySoft, borderRadius: 8, paddingHorizontal: 8, paddingVertical: 3.5 },
  techniqueBadgeText: { color: theme.colors.primary, fontSize: 10.5, fontWeight: '700' },
  defenseNote: { flexDirection: 'row', alignItems: 'center', gap: 6, marginTop: 8 },
  defenseText: { flex: 1, color: '#7A4E00', fontSize: 11.5, lineHeight: 16 },
  downloadRow: { flexDirection: 'row', gap: 10, marginTop: 12 },
  downloadBtn: { flex: 1, minHeight: 46, alignItems: 'center', justifyContent: 'center', backgroundColor: theme.colors.primary, borderRadius: 12 },
  downloadText: { color: '#FFFFFF', fontSize: 13, fontWeight: '700' },
  downloadError: { color: theme.colors.danger, fontSize: 12, marginTop: 10, lineHeight: 18 },
  quotaNote: { color: theme.colors.muted, fontSize: 11.5, marginTop: 6, lineHeight: 17 },
  quotaBanner: { flexDirection: 'row', alignItems: 'center', gap: 8, backgroundColor: '#FFF4E5', borderRadius: 11, padding: 11, marginBottom: 4 },
  quotaBannerText: { flex: 1, color: '#7A4E00', fontSize: 12, lineHeight: 17 },
  reviewBlock: { marginTop: 12 },
  verdictRow: { flexDirection: 'row', alignItems: 'center', gap: 10, marginBottom: 8 },
  verdictPill: { borderRadius: 9, paddingHorizontal: 10, paddingVertical: 5, backgroundColor: '#F1F3F9' },
  verdictPassed: { backgroundColor: '#E7F6EF' }, verdictFailed: { backgroundColor: '#FEF3F2' }, verdictUnavailable: { backgroundColor: '#FFF4E5' },
  verdictText: { fontSize: 12, fontWeight: '700', color: theme.colors.muted },
  coverageNote: { color: theme.colors.muted, fontSize: 11.5 },
  droppedBox: { backgroundColor: '#FFF4E5', borderRadius: 11, padding: 12, marginBottom: 8 },
  droppedTitle: { color: '#7A4E00', fontSize: 12, fontWeight: '700', marginBottom: 5 },
  droppedItem: { color: '#7A4E00', fontSize: 11.5, lineHeight: 17 },
  issueList: { gap: 6, marginBottom: 8 },
  issueRow: { flexDirection: 'row', alignItems: 'flex-start', gap: 8 },
  severityTag: { borderRadius: 6, paddingHorizontal: 6, paddingVertical: 2, backgroundColor: '#F1F3F9', color: theme.colors.muted, fontSize: 10, fontWeight: '700', marginTop: 2 },
  severityMust: { backgroundColor: '#FEF3F2', color: theme.colors.danger },
  severitySuggest: { backgroundColor: '#FFF4E5', color: theme.colors.warning },
  issueText: { flex: 1, color: theme.colors.ink, fontSize: 12.5, lineHeight: 18 },
  shareBtn: { marginTop: 12, minHeight: 44, alignItems: 'center', justifyContent: 'center', borderWidth: 1, borderColor: theme.colors.primary, borderRadius: 12 },
  shareText: { color: theme.colors.primary, fontSize: 13, fontWeight: '700' },
  muted: { color: theme.colors.muted, fontSize: 12 },
});
