import { useCallback, useEffect, useState } from 'react';
import { ActivityIndicator, Alert, Pressable, ScrollView, StyleSheet, Text, View } from 'react-native';
import { Ionicons } from '@expo/vector-icons';
import * as Haptics from 'expo-haptics';
import { router } from 'expo-router';
import { SafeAreaView } from 'react-native-safe-area-context';
import { Button, Dialog, Portal, Text as PaperText } from 'react-native-paper';
import { deleteResumeVersion, listResumeVersions, type ResumeVersionGroup, type ResumeVersionItem } from '../../api/resumeApi';
import { getSelectedVersionId, setSelectedVersionId } from '../../profile/versionSelection';
import { useI18n, translate } from '../../i18n';
import type { MessageKey } from '../../i18n/types';
import { theme } from '../../theme';

const ELEVATION_KEYS: Record<string, MessageKey> = {
  conservative: 'versions.elevation.conservative', standard: 'versions.elevation.standard', elevated: 'versions.elevation.elevated',
};
const LOCALE_KEYS: Record<string, MessageKey> = {
  'zh-CN': 'versions.locale.zh-CN', 'en-US': 'versions.locale.en-US', 'zh-en': 'versions.locale.zh-en',
};
const REVIEW_KEYS: Record<string, MessageKey> = {
  passed: 'versions.review.passed', failed: 'versions.review.failed', pending: 'versions.review.pending', skipped: 'versions.review.skipped',
};

/**
 * The versions of the resume the user has produced. Each optimized draft is one version;
 * tapping a row selects it as the resume the 简历 tab shows (newest first within a profile, so
 * "the latest version on top" reads the same way as the list order). Deleting a version needs
 * confirmation because the draft's exported files die with it.
 */
export default function ResumeVersionsRoute() {
  const { t } = useI18n();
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
      setLoadError(cause instanceof Error ? cause.message : translate('versions.errorLoad'));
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
    Alert.alert(t('versions.selectedTitle'), t('versions.selectedBody'), [
      { text: t('versions.stayInList') },
      { text: t('versions.viewThisVersion'), onPress: () => router.push({ pathname: '/resume/preview', params: { id: item.id } }) },
      { text: t('versions.backToResume'), onPress: () => router.back() },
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
      Alert.alert(t('versions.deleteFailedTitle'), cause instanceof Error ? cause.message : t('versions.deleteFailedFallback'));
    } finally { setDeleteBusy(false); setDeleting(null); }
  }

  const totalVersions = groups.reduce((sum, group) => sum + group.versions.length, 0);

  return (
    <SafeAreaView style={styles.safe} edges={['top', 'bottom']}>
      <View style={styles.header}>
        <Pressable accessibilityRole="button" onPress={() => router.back()} hitSlop={12} style={styles.back}>
          <Ionicons name="chevron-back" size={22} color={theme.colors.ink} />
        </Pressable>
        <Text style={styles.title}>{t('versions.title')}</Text>
      </View>
      <ScrollView contentContainerStyle={styles.content}>
        <Text style={styles.subtitle}>{t('versions.subtitle')}</Text>
        {loadError ? <View accessibilityRole="alert" style={styles.errorBox}><Text style={styles.errorText}>{loadError}</Text><Pressable accessibilityRole="button" onPress={() => void refresh()} style={styles.retryAction}><Text style={styles.retryText}>{t('common.retry')}</Text></Pressable></View> : null}
        {loading ? <View style={styles.loading}><ActivityIndicator color={theme.colors.primary} /><Text style={styles.muted}>{t('versions.reading')}</Text></View> : null}
        {!loading && totalVersions === 0 ? (
          <View style={styles.empty}><Text style={styles.emptyTitle}>{t('versions.emptyTitle')}</Text><Text style={styles.emptyText}>{t('versions.emptyText')}</Text></View>
        ) : null}
        {!loading && groups.map((group) => (
          <View key={group.profile_id} style={styles.group}>
            <Text style={styles.groupTitle}>{group.contact_name || t('versions.profileFallback')}{group.is_active ? t('versions.currentSuffix') : ''}</Text>
            {group.versions.length === 0 ? <Text style={styles.muted}>{t('versions.emptyForProfile')}</Text> : null}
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
                      <Text style={styles.rowTitle}>{index === 0 ? t('versions.latestPrefix') : ''}{ELEVATION_KEYS[item.elevation_level] ? t(ELEVATION_KEYS[item.elevation_level]) : item.elevation_level} · {LOCALE_KEYS[item.locale] ? t(LOCALE_KEYS[item.locale]) : item.locale}</Text>
                      {selected ? <View style={styles.selectedPill}><Text style={styles.selectedPillText}>{t('versions.viewing')}</Text></View> : null}
                    </View>
                    <Text style={styles.rowMeta}>
                      {formatDate(item.created_at)}{item.job ? t('versions.jobTag', { title: item.job.title, company: item.job.company ? t('versions.jobCompany', { company: item.job.company }) : '' }) : ''}
                    </Text>
                    <Text style={styles.rowMeta}>
                      {REVIEW_KEYS[item.reviewer_status] ? t(REVIEW_KEYS[item.reviewer_status]) : item.reviewer_status}
                      {item.exports.length > 0 ? t('versions.exported', { count: item.exports.length, downloadable: exportDone ? t('versions.downloadable') : '' }) : ''}
                    </Text>
                  </View>
                  <Pressable
                    accessibilityRole="button"
                    accessibilityLabel={t('versions.deleteA11y')}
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
          <Dialog.Title>{t('versions.deleteTitle')}</Dialog.Title>
          <Dialog.Content>
            <PaperText style={styles.conflictText}>{t('versions.deleteBody')}</PaperText>
          </Dialog.Content>
          <Dialog.Actions>
            <Button onPress={() => setDeleting(null)}>{t('common.cancel')}</Button>
            <Button mode="contained" buttonColor={theme.colors.danger} loading={deleteBusy} onPress={() => void confirmDelete()}>{t('common.delete')}</Button>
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
  retryAction: { alignSelf: 'flex-start', marginTop: 8, paddingVertical: 2 },
  retryText: { color: theme.colors.danger, fontSize: 12, fontWeight: '700' },
  empty: { backgroundColor: theme.colors.surface, borderWidth: 1, borderColor: theme.colors.border, borderRadius: 18, alignItems: 'center', padding: 26 },
  emptyTitle: { color: theme.colors.ink, fontSize: 15, fontWeight: '700' },
  emptyText: { color: theme.colors.muted, fontSize: 12.5, lineHeight: 19, marginTop: 8, textAlign: 'center' },
  conflictText: { color: theme.colors.ink, fontSize: 13, lineHeight: 20 },
});
