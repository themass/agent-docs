import { useCallback, useEffect, useState } from 'react';
import { RefreshControl, ScrollView, StyleSheet, Text, View } from 'react-native';
import * as Haptics from 'expo-haptics';
import { BottomSheetBackdrop, BottomSheetFlatList, BottomSheetModal, BottomSheetView, TouchableOpacity, type BottomSheetBackdropProps } from '@gorhom/bottom-sheet';
import { SafeAreaView } from 'react-native-safe-area-context';
import { Button, Text as PaperText } from 'react-native-paper';
import { listApplications, updateApplicationStatus, type Application, type ApplicationStatus } from '../../api/applicationApi';
import { useAuth } from '../../auth/AuthProvider';
import { useI18n, translate } from '../../i18n';
import type { MessageKey } from '../../i18n/types';
import { theme } from '../../theme';

const STATUS_KEYS: Record<ApplicationStatus, { label: MessageKey; hint: MessageKey }> = {
  evaluated: { label: 'applications.status.evaluated.label', hint: 'applications.status.evaluated.hint' },
  applied: { label: 'applications.status.applied.label', hint: 'applications.status.applied.hint' },
  interviewing: { label: 'applications.status.interviewing.label', hint: 'applications.status.interviewing.hint' },
  offer: { label: 'applications.status.offer.label', hint: 'applications.status.offer.hint' },
  rejected: { label: 'applications.status.rejected.label', hint: 'applications.status.rejected.hint' },
  skipped: { label: 'applications.status.skipped.label', hint: 'applications.status.skipped.hint' },
};
const STATUS_OPTIONS: { value: ApplicationStatus; labelKey: MessageKey; hintKey: MessageKey }[] = (
  Object.keys(STATUS_KEYS) as ApplicationStatus[]
).map((value) => ({ value, labelKey: STATUS_KEYS[value].label, hintKey: STATUS_KEYS[value].hint }));

function renderBackdrop(props: BottomSheetBackdropProps) {
  return <BottomSheetBackdrop {...props} appearsOnIndex={0} disappearsOnIndex={-1} opacity={0.4} pressBehavior="close" />;
}

export default function ApplicationsRoute() {
  const { activeProfileId } = useAuth();
  const { t } = useI18n();
  const [applications, setApplications] = useState<Application[]>([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [busyId, setBusyId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [sheetApp, setSheetApp] = useState<Application | null>(null);

  const load = useCallback(async (refresh = false) => {
    if (!activeProfileId) { setApplications([]); setLoading(false); return; }
    if (refresh) setRefreshing(true); else setLoading(true);
    setError(null);
    try { setApplications(await listApplications(activeProfileId)); }
    catch (cause) { setError(cause instanceof Error ? cause.message : translate('applications.errorLoad')); }
    finally { setLoading(false); setRefreshing(false); }
  }, [activeProfileId]);

  useEffect(() => {
    const timer = setTimeout(() => { void load(); }, 0);
    return () => clearTimeout(timer);
  }, [load]);

  function openSheet(application: Application) {
    setSheetApp(application);
    void Haptics.selectionAsync();
  }

  async function changeStatus(status: ApplicationStatus) {
    const application = sheetApp;
    if (!activeProfileId || !application || status === (application.status ?? 'evaluated')) return;
    setBusyId(application.id); setError(null);
    try {
      const updated = await updateApplicationStatus(activeProfileId, application.id, status);
      setApplications((current) => current.map((item) => item.id === updated.id ? updated : item));
      await Haptics.notificationAsync(Haptics.NotificationFeedbackType.Success);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : t('applications.errorUpdate'));
      await Haptics.notificationAsync(Haptics.NotificationFeedbackType.Error);
    } finally {
      setBusyId(null);
      setSheetApp(null);
    }
  }

  return <SafeAreaView style={styles.safe} edges={['top']}>
    <ScrollView contentContainerStyle={styles.content} refreshControl={<RefreshControl refreshing={refreshing} onRefresh={() => void load(true)} tintColor={theme.colors.primary} />}>
      <Text style={styles.kicker}>{t('applications.kicker')}</Text><Text style={styles.title}>{t('applications.title')}</Text><Text style={styles.subtitle}>{t('applications.subtitle')}</Text>
      {error ? <View accessibilityRole="alert" style={styles.errorBox}><Text style={styles.errorText}>{error}</Text><Text accessibilityRole="button" onPress={() => void load()} style={styles.retryText}>{t('common.retry')}</Text></View> : null}
      {loading ? <View style={styles.loading}><Text style={styles.muted}>{t('applications.loading')}</Text></View> : null}
      {!loading && !activeProfileId ? <Empty title={t('applications.emptyNoProfileTitle')} body={t('applications.emptyNoProfileBody')} /> : null}
      {!loading && activeProfileId && applications.length === 0 ? <Empty title={t('applications.emptyListTitle')} body={t('applications.emptyListBody')} /> : null}
      {!loading ? applications.map((application) => <View key={application.id} style={styles.card}>
        <View style={styles.cardTop}><View style={styles.cardCopy}><Text style={styles.company}>{application.company || t('applications.unknownCompany')}</Text><Text style={styles.role}>{application.title || t('applications.unknownRole')}</Text></View><View style={styles.currentStatus}><Text style={styles.currentStatusText}>{t(STATUS_KEYS[application.status ?? 'evaluated'].label)}</Text></View></View>
        <Text style={styles.meta}>{application.applied_at ? t('applications.appliedOn', { date: application.applied_at.slice(0, 10) }) : t('applications.noAppliedDate')}{application.follow_up_on ? t('applications.followUp', { date: application.follow_up_on.slice(0, 10) }) : ''}</Text>
        {application.note ? <Text numberOfLines={3} style={styles.note}>{application.note}</Text> : null}
        <Button mode="outlined" compact onPress={() => openSheet(application)} disabled={busyId === application.id} style={styles.updateBtn}>
          {busyId === application.id ? t('applications.updating') : t('applications.updateStage')}
        </Button>
      </View>) : null}
    </ScrollView>
    {sheetApp ? <BottomSheetModal
      snapPoints={['45%', '80%']}
      enablePanDownToClose
      backdropComponent={renderBackdrop}
      backgroundStyle={{ backgroundColor: theme.colors.surface }}
      handleIndicatorStyle={{ backgroundColor: theme.colors.border }}
      onDismiss={() => setSheetApp(null)}
    >
      <BottomSheetView style={styles.sheetHeader}>
        <PaperText variant="titleMedium" style={styles.sheetTitle}>{t('applications.sheetTitle')}</PaperText>
        <PaperText variant="bodySmall" style={styles.muted}>{sheetApp.company || t('applications.unknownCompany')} · {sheetApp.title || t('applications.unknownRole')}</PaperText>
      </BottomSheetView>
      <BottomSheetFlatList
        data={STATUS_OPTIONS}
        keyExtractor={(item) => item.value}
        renderItem={({ item }) => {
          const selected = (sheetApp.status ?? 'evaluated') === item.value;
          return <TouchableOpacity accessibilityRole="button" activeOpacity={0.7} onPress={() => void changeStatus(item.value)} style={[styles.sheetRow, selected && styles.sheetRowSelected]}>
            <View style={styles.sheetRowCopy}><Text style={[styles.sheetRowLabel, selected && styles.sheetRowLabelSelected]}>{t(item.labelKey)}</Text><Text style={styles.sheetRowHint}>{t(item.hintKey)}</Text></View>
            {selected ? <Text style={styles.sheetCheck}>✓</Text> : null}
          </TouchableOpacity>;
        }}
        contentContainerStyle={styles.sheetList}
      />
    </BottomSheetModal> : null}
  </SafeAreaView>;
}

function Empty({ title, body }: { title: string; body: string }) {
  return <View style={styles.empty}><View style={styles.icon}><Text style={styles.iconText}>↗</Text></View><Text style={styles.emptyTitle}>{title}</Text><Text style={styles.emptyBody}>{body}</Text></View>;
}

const styles = StyleSheet.create({
  safe: { flex: 1, backgroundColor: theme.colors.background }, content: { paddingHorizontal: 21, paddingTop: 16, paddingBottom: 32 },
  kicker: { color: theme.colors.primary, fontSize: 10, fontWeight: '800', letterSpacing: 1.8 }, title: { color: theme.colors.ink, fontSize: 28, fontWeight: '700', marginTop: 8 }, subtitle: { color: theme.colors.muted, fontSize: 13, lineHeight: 20, marginTop: 6, marginBottom: 19 },
  card: { backgroundColor: theme.colors.surface, borderWidth: 1, borderColor: theme.colors.border, borderRadius: 18, padding: 16, marginBottom: 11 }, cardTop: { flexDirection: 'row', alignItems: 'flex-start' }, cardCopy: { flex: 1 }, company: { color: theme.colors.ink, fontSize: 16, fontWeight: '700' }, role: { color: theme.colors.muted, fontSize: 13, marginTop: 4 }, currentStatus: { backgroundColor: theme.colors.primarySoft, borderRadius: 20, paddingHorizontal: 10, paddingVertical: 6, marginLeft: 9 }, currentStatusText: { color: theme.colors.primary, fontSize: 10, fontWeight: '700' }, meta: { color: theme.colors.muted, fontSize: 11, marginTop: 13 }, note: { color: theme.colors.ink, fontSize: 12, lineHeight: 18, marginTop: 10 },
  updateBtn: { marginTop: 12, alignSelf: 'flex-start', minWidth: 130 },
  sheetHeader: { paddingHorizontal: 20, paddingTop: 4, paddingBottom: 12 }, sheetTitle: { color: theme.colors.ink, fontWeight: '700' },
  sheetList: { paddingHorizontal: 12, paddingBottom: 24 },
  sheetRow: { flexDirection: 'row', alignItems: 'center', borderRadius: 13, paddingHorizontal: 14, paddingVertical: 12, marginBottom: 6, backgroundColor: theme.colors.background },
  sheetRowSelected: { backgroundColor: theme.colors.primarySoft },
  sheetRowCopy: { flex: 1 }, sheetRowLabel: { color: theme.colors.ink, fontSize: 15, fontWeight: '600' }, sheetRowLabelSelected: { color: theme.colors.primary }, sheetRowHint: { color: theme.colors.muted, fontSize: 11, marginTop: 3 }, sheetCheck: { color: theme.colors.primary, fontSize: 16, fontWeight: '800' },
  muted: { color: theme.colors.muted },
  empty: { alignItems: 'center', backgroundColor: theme.colors.surface, borderWidth: 1, borderColor: theme.colors.border, borderRadius: 20, padding: 24, marginTop: 4 }, icon: { width: 48, height: 48, borderRadius: 15, backgroundColor: theme.colors.primarySoft, alignItems: 'center', justifyContent: 'center', marginBottom: 14 }, iconText: { color: theme.colors.primary, fontSize: 23, fontWeight: '700' }, emptyTitle: { color: theme.colors.ink, fontSize: 16, fontWeight: '700' }, emptyBody: { color: theme.colors.muted, fontSize: 12, lineHeight: 19, textAlign: 'center', marginTop: 7 },
  loading: { alignItems: 'center', gap: 10, paddingVertical: 50 }, errorBox: { backgroundColor: '#FEF3F2', borderRadius: 12, padding: 13, marginBottom: 12 }, errorText: { color: theme.colors.danger, fontSize: 12, lineHeight: 18 }, retryText: { color: theme.colors.danger, fontSize: 12, fontWeight: '700', marginTop: 8 },
});
