import { useCallback, useEffect, useState } from 'react';
import { ActivityIndicator, Alert, Pressable, ScrollView, StyleSheet, Text, View } from 'react-native';
import { Ionicons } from '@expo/vector-icons';
import * as Haptics from 'expo-haptics';
import { router } from 'expo-router';
import { SafeAreaView } from 'react-native-safe-area-context';
import { Button, Dialog, Portal, Text as PaperText } from 'react-native-paper';
import { deleteResumeVersion, listResumeVersions, type ResumeVersionGroup, type ResumeVersionItem } from '../../api/resumeApi';
import { getSelectedVersionId, setSelectedVersionId } from '../../profile/versionSelection';
import { theme } from '../../theme';

const ELEVATION_LABELS: Record<string, string> = {
  conservative: '保守', standard: '标准', elevated: '高拔高',
};
const LOCALE_LABELS: Record<string, string> = {
  'zh-CN': '中文', 'en-US': '英文', 'zh-en': '中英双语',
};
const REVIEW_LABELS: Record<string, string> = {
  passed: '质检通过', failed: '质检未通过', pending: '质检中', skipped: '未质检',
};

/**
 * The versions of the resume the user has produced. Each optimized draft is one version;
 * tapping a row selects it as the resume the 简历 tab shows (newest first within a profile, so
 * "the latest version on top" reads the same way as the list order). Deleting a version needs
 * confirmation because the draft's exported files die with it.
 */
export default function ResumeVersionsRoute() {
  const [groups, setGroups] = useState<ResumeVersionGroup[]>([]);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [deleting, setDeleting] = useState<{ groupId: string; item: ResumeVersionItem } | null>(null);
  const [deleteBusy, setDeleteBusy] = useState(false);
  const [selectedId, setSelectedId] = useState<string | null>(() => getSelectedVersionId());

  const refresh = useCallback(async () => {
    setLoadError(null);
    try {
      const result = await listResumeVersions();
      setGroups(result.groups ?? []);
    } catch (cause) {
      setLoadError(cause instanceof Error ? cause.message : '暂时无法读取简历版本。');
    } finally { setLoading(false); }
  }, []);

  useEffect(() => {
    const timer = setTimeout(() => { void refresh(); }, 0);
    return () => clearTimeout(timer);
  }, [refresh]);

  function pickVersion(groupId: string, item: ResumeVersionItem) {
    setSelectedId(item.id);
    setSelectedVersionId(item.id);
    Haptics.selectionAsync().catch(() => {});
    Alert.alert('已选中该版本', '这一版的内容可以在「版本预览」里直接查看；「简历」页现在显示的也是这一版。', [
      { text: '留在版本列表' },
      { text: '查看这一版', onPress: () => router.push({ pathname: '/resume/preview', params: { id: item.id } }) },
      { text: '返回简历', onPress: () => router.back() },
    ]);
  }

  async function confirmDelete() {
    if (!deleting || deleteBusy) return;
    setDeleteBusy(true);
    try {
      await deleteResumeVersion(deleting.item.id);
      setGroups((current) => current.map((group) => (
        group.profile_id === deleting.groupId
          ? { ...group, versions: group.versions.filter((v) => v.id !== deleting.item.id) }
          : group
      )));
      if (selectedId === deleting.item.id) {
        setSelectedId(null);
        setSelectedVersionId(null);
      }
      await Haptics.notificationAsync(Haptics.NotificationFeedbackType.Success);
    } catch (cause) {
      Alert.alert('删除失败', cause instanceof Error ? cause.message : '请稍后再试。');
    } finally { setDeleteBusy(false); setDeleting(null); }
  }

  const totalVersions = groups.reduce((sum, group) => sum + group.versions.length, 0);

  return (
    <SafeAreaView style={styles.safe} edges={['top', 'bottom']}>
      <View style={styles.header}>
        <Pressable accessibilityRole="button" onPress={() => router.back()} hitSlop={12} style={styles.back}>
          <Ionicons name="chevron-back" size={22} color={theme.colors.ink} />
        </Pressable>
        <Text style={styles.title}>简历版本</Text>
      </View>
      <ScrollView contentContainerStyle={styles.content}>
        <Text style={styles.subtitle}>每一版优化稿都是一个版本。点选后「简历」页切换到这一版；最新生成的在最上面。</Text>
        {loadError ? <View style={styles.errorBox}><Text style={styles.errorText}>{loadError}</Text></View> : null}
        {loading ? <View style={styles.loading}><ActivityIndicator color={theme.colors.primary} /><Text style={styles.muted}>正在读取版本…</Text></View> : null}
        {!loading && totalVersions === 0 ? (
          <View style={styles.empty}><Text style={styles.emptyTitle}>还没有优化稿</Text><Text style={styles.emptyText}>在「简历」页点「优化并下载」生成第一版，这里就会出现它的版本记录。</Text></View>
        ) : null}
        {!loading && groups.map((group) => (
          <View key={group.profile_id} style={styles.group}>
            <Text style={styles.groupTitle}>{group.contact_name || '职业档案'}{group.is_active ? '（当前）' : ''}</Text>
            {group.versions.length === 0 ? <Text style={styles.muted}>这个档案还没有优化稿。</Text> : null}
            {group.versions.map((item, index) => {
              const selected = selectedId === item.id;
              const exportDone = item.exports.find((e) => e.status === 'done');
              return (
                <Pressable
                  key={item.id}
                  accessibilityRole="button"
                  onPress={() => pickVersion(group.profile_id, item)}
                  style={({ pressed }) => [styles.row, pressed && styles.rowPressed, selected && styles.rowSelected]}
                >
                  <View style={styles.rowCopy}>
                    <View style={styles.rowTitleLine}>
                      <Text style={styles.rowTitle}>{index === 0 ? '最新 · ' : ''}{ELEVATION_LABELS[item.elevation_level] ?? item.elevation_level} · {LOCALE_LABELS[item.locale] ?? item.locale}</Text>
                      {selected ? <View style={styles.selectedPill}><Text style={styles.selectedPillText}>正在查看</Text></View> : null}
                    </View>
                    <Text style={styles.rowMeta}>
                      {formatDate(item.created_at)}{item.job ? ` · 针对「${item.job.title}${item.job.company ? ` @ ${item.job.company}` : ''}」` : ''}
                    </Text>
                    <Text style={styles.rowMeta}>
                      {REVIEW_LABELS[item.reviewer_status] ?? item.reviewer_status}
                      {item.exports.length > 0 ? ` · 已导出 ${item.exports.length} 个文件${exportDone ? '（可下载）' : ''}` : ''}
                    </Text>
                  </View>
                  <Pressable
                    accessibilityRole="button"
                    accessibilityLabel="删除这个版本"
                    hitSlop={10}
                    onPress={() => setDeleting({ groupId: group.profile_id, item })}
                    style={styles.trash}
                  >
                    <Ionicons name="trash-outline" size={19} color={theme.colors.muted} />
                  </Pressable>
                </Pressable>
              );
            })}
          </View>
        ))}
      </ScrollView>
      <Portal>
        <Dialog visible={deleting !== null} onDismiss={() => !deleteBusy && setDeleting(null)}>
          <Dialog.Title>删除这个版本？</Dialog.Title>
          <Dialog.Content>
            <PaperText style={styles.conflictText}>该版本已导出的文件会一起删除，档案本身不受影响。此操作不能撤销。</PaperText>
          </Dialog.Content>
          <Dialog.Actions>
            <Button onPress={() => setDeleting(null)}>取消</Button>
            <Button mode="contained" buttonColor={theme.colors.danger} loading={deleteBusy} onPress={() => void confirmDelete()}>删除</Button>
          </Dialog.Actions>
        </Dialog>
      </Portal>
    </SafeAreaView>
  );
}

function formatDate(iso: string): string {
  const match = /^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2})/.exec(iso);
  if (match) return `${match[1]}-${match[2]}-${match[3]} ${match[4]}:${match[5]}`;
  return iso.slice(0, 10);
}

const styles = StyleSheet.create({
  safe: { flex: 1, backgroundColor: theme.colors.background },
  header: { flexDirection: 'row', alignItems: 'center', gap: 6, paddingHorizontal: 14, paddingVertical: 10 },
  back: { width: 32, height: 32, alignItems: 'center', justifyContent: 'center' },
  title: { color: theme.colors.ink, fontSize: 18, fontWeight: '700' },
  content: { paddingHorizontal: 21, paddingBottom: 30 },
  subtitle: { color: theme.colors.muted, fontSize: 12.5, lineHeight: 19, marginBottom: 14 },
  group: { marginBottom: 20 },
  groupTitle: { color: theme.colors.ink, fontSize: 13, fontWeight: '700', marginBottom: 8 },
  row: { flexDirection: 'row', alignItems: 'center', borderWidth: 1, borderColor: theme.colors.border, backgroundColor: theme.colors.surface, borderRadius: 14, paddingHorizontal: 15, paddingVertical: 13, marginBottom: 8 },
  rowPressed: { opacity: 0.7 },
  rowSelected: { borderColor: theme.colors.primary, backgroundColor: theme.colors.primarySoft },
  rowCopy: { flex: 1, marginRight: 10 },
  rowTitleLine: { flexDirection: 'row', alignItems: 'center', gap: 8 },
  rowTitle: { color: theme.colors.ink, fontSize: 13.5, fontWeight: '700', flexShrink: 1 },
  selectedPill: { backgroundColor: theme.colors.primary, borderRadius: 8, paddingHorizontal: 7, paddingVertical: 3 },
  selectedPillText: { color: '#FFFFFF', fontSize: 10, fontWeight: '700' },
  rowMeta: { color: theme.colors.muted, fontSize: 11.5, marginTop: 5 },
  trash: { padding: 8 },
  loading: { alignItems: 'center', gap: 11, paddingVertical: 45 },
  muted: { color: theme.colors.muted, fontSize: 12 },
  errorBox: { padding: 12, backgroundColor: '#FEF3F2', borderRadius: 12, marginBottom: 12 },
  errorText: { color: theme.colors.danger, fontSize: 12, lineHeight: 18 },
  empty: { backgroundColor: theme.colors.surface, borderWidth: 1, borderColor: theme.colors.border, borderRadius: 18, alignItems: 'center', padding: 26 },
  emptyTitle: { color: theme.colors.ink, fontSize: 15, fontWeight: '700' },
  emptyText: { color: theme.colors.muted, fontSize: 12.5, lineHeight: 19, marginTop: 8, textAlign: 'center' },
  conflictText: { color: theme.colors.ink, fontSize: 13, lineHeight: 20 },
});
