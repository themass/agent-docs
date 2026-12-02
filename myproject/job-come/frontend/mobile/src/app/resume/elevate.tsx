import { useCallback, useEffect, useRef, useState } from 'react';
import { ActivityIndicator, Pressable, ScrollView, StyleSheet, Text, View } from 'react-native';
import { Stack, useLocalSearchParams } from 'expo-router';
import { WebView } from 'react-native-webview';
import { DownloadTask, File, Paths } from 'expo-file-system';
import * as Sharing from 'expo-sharing';
import * as Haptics from 'expo-haptics';
import { getProfile, type Profile } from '../../api/profileApi';
import {
  exportProfile, getExportJob, PREVIEW_STAGES, streamElevatePreview,
  type ElevationLevel, type ElevatePreview, type ExportFormat, type PreviewProgress, type ResumeTrack,
} from '../../api/resumeApi';
import { useAuth } from '../../auth/AuthProvider';
import { theme } from '../../theme';

const LEVELS: { key: ElevationLevel; label: string; note: string }[] = [
  { key: 'conservative', label: '保守', note: '只用档案里已有的事实，不改口径' },
  { key: 'standard', label: '标准', note: '重述成果，补齐结构与量化表达' },
  { key: 'elevated', label: '拔高', note: '按目标岗位关键词强化定位与影响' },
];

export default function ResumeElevateRoute() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const { activeProfileId } = useAuth();
  const profileId = id ?? activeProfileId ?? '';

  const [profile, setProfile] = useState<Profile | null>(null);
  const [level, setLevel] = useState<ElevationLevel>('elevated');
  const [locale, setLocale] = useState<ResumeTrack>('zh-CN');
  const [progress, setProgress] = useState<PreviewProgress>({});
  const [running, setRunning] = useState(false);
  const [preview, setPreview] = useState<ElevatePreview | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [exportState, setExportState] = useState<{ busy: boolean; format: ExportFormat | null; message: string | null; fileUri: string | null; fileName: string | null }>({ busy: false, format: null, message: null, fileUri: null, fileName: null });
  const abort = useRef<AbortController | null>(null);

  useEffect(() => {
    if (!profileId) return;
    void getProfile(profileId).then(setProfile).catch((cause: unknown) => setError(cause instanceof Error ? cause.message : '暂时无法读取档案。'));
  }, [profileId]);

  useEffect(() => () => abort.current?.abort(), []);

  const generate = useCallback(async (force: boolean) => {
    if (!profileId) return;
    abort.current?.abort();
    const controller = new AbortController();
    abort.current = controller;
    setRunning(true); setError(null); setProgress({}); setExportState({ busy: false, format: null, message: null, fileUri: null, fileName: null });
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

  async function download(format: ExportFormat) {
    if (!profileId) return;
    setExportState({ busy: true, format, message: null, fileUri: null, fileName: null });
    try {
      let job = await exportProfile(profileId, { format, locale, elevationLevel: level, draftId: preview?.draft.id ?? null });
      // Export is a background job: poll until it names a download URL.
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
        <Pressable accessibilityRole="button" disabled={running || !profileId} onPress={() => void generate(false)} style={[styles.primary, (running || !profileId) && styles.dim]}>
          {running ? <ActivityIndicator color="#FFFFFF" /> : <Text style={styles.primaryText}>{preview ? '重新生成优化稿' : '生成优化稿'}</Text>}
        </Pressable>
        {preview ? <Pressable accessibilityRole="button" disabled={running} onPress={() => void generate(true)} style={styles.secondary}><Text style={styles.secondaryText}>忽略缓存，按当前档案重来</Text></Pressable> : null}
      </View>

      {running ? <View style={styles.card}>
        <Text style={styles.cardTitle}>正在优化</Text>
        {PREVIEW_STAGES.map((stage) => {
          const state = progress[stage.id];
          return <View key={stage.id} style={styles.stageRow}>
            <Text style={[styles.stageDot, state === 'done' && styles.stageDotDone, state === 'running' && styles.stageDotRunning]}>{state === 'done' ? '✓' : state === 'running' ? '●' : '○'}</Text>
            <Text style={[styles.stageLabel, state === 'done' && styles.stageLabelDone]}>{stage.label}</Text>
          </View>;
        })}
      </View> : null}

      {error ? <Notice text={error} /> : null}

      {preview ? <>
        <View style={styles.previewCard}>
          <Text style={styles.cardTitle}>优化后预览</Text>
          <Text style={styles.previewHint}>下面是简历的真实排版。可上下滑动查看，确认后下载。</Text>
          <View style={styles.webWrap}><WebView originWhitelist={['*']} source={{ html: preview.html }} style={styles.web} javaScriptEnabled={false} scrollEnabled /></View>
        </View>
        <View style={styles.card}>
          <Text style={styles.cardTitle}>下载简历</Text>
          <View style={styles.downloadRow}>
            <Pressable accessibilityRole="button" disabled={exportState.busy} onPress={() => void download('pdf')} style={[styles.downloadBtn, exportState.busy && styles.dim]}>
              <Text style={styles.downloadText}>{exportState.busy && exportState.format === 'pdf' ? '生成中…' : '下载 PDF'}</Text>
            </Pressable>
            <Pressable accessibilityRole="button" disabled={exportState.busy} onPress={() => void download('docx')} style={[styles.downloadBtn, exportState.busy && styles.dim]}>
              <Text style={styles.downloadText}>{exportState.busy && exportState.format === 'docx' ? '生成中…' : '下载 Word'}</Text>
            </Pressable>
          </View>
          {exportState.message ? <Text style={styles.downloadError}>{exportState.message}</Text> : null}
          {exportState.fileUri ? <Pressable accessibilityRole="button" onPress={() => void share()} style={styles.shareBtn}><Text style={styles.shareText}>打开或分享 {exportState.fileName}</Text></Pressable> : null}
        </View>
      </> : null}
    </ScrollView>
  </>;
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
  primary: { minHeight: 48, alignItems: 'center', justifyContent: 'center', backgroundColor: theme.colors.primary, borderRadius: 12, marginTop: 15 },
  primaryText: { color: '#FFFFFF', fontSize: 14, fontWeight: '700' }, dim: { opacity: 0.55 },
  secondary: { minHeight: 44, alignItems: 'center', justifyContent: 'center', borderWidth: 1, borderColor: theme.colors.primary, borderRadius: 12, marginTop: 10 },
  secondaryText: { color: theme.colors.primary, fontSize: 13, fontWeight: '700' },
  stageRow: { flexDirection: 'row', alignItems: 'center', gap: 10, paddingVertical: 6 },
  stageDot: { color: theme.colors.muted, fontSize: 13, width: 16, textAlign: 'center' },
  stageDotRunning: { color: theme.colors.primary }, stageDotDone: { color: theme.colors.success },
  stageLabel: { color: theme.colors.muted, fontSize: 13, flex: 1 }, stageLabelDone: { color: theme.colors.ink },
  notice: { backgroundColor: '#FEF3F2', borderRadius: 12, padding: 12, marginBottom: 14 },
  noticeText: { color: theme.colors.danger, fontSize: 12, lineHeight: 18 },
  previewCard: { backgroundColor: theme.colors.surface, borderWidth: 1, borderColor: theme.colors.border, borderRadius: 18, padding: 12, marginBottom: 14 },
  previewHint: { color: theme.colors.muted, fontSize: 12, marginBottom: 10 },
  webWrap: { borderWidth: 1, borderColor: theme.colors.border, borderRadius: 10, overflow: 'hidden', height: 520, backgroundColor: '#FFFFFF' },
  web: { flex: 1, backgroundColor: '#FFFFFF' },
  downloadRow: { flexDirection: 'row', gap: 10 },
  downloadBtn: { flex: 1, minHeight: 46, alignItems: 'center', justifyContent: 'center', backgroundColor: theme.colors.primary, borderRadius: 12 },
  downloadText: { color: '#FFFFFF', fontSize: 13, fontWeight: '700' },
  downloadError: { color: theme.colors.danger, fontSize: 12, marginTop: 10, lineHeight: 18 },
  shareBtn: { marginTop: 12, minHeight: 44, alignItems: 'center', justifyContent: 'center', borderWidth: 1, borderColor: theme.colors.primary, borderRadius: 12 },
  shareText: { color: theme.colors.primary, fontSize: 13, fontWeight: '700' },
});
