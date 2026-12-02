import { useCallback, useEffect, useState } from 'react';
import { RefreshControl, ScrollView, StyleSheet, Text, View } from 'react-native';
import * as Haptics from 'expo-haptics';
import { BottomSheetBackdrop, BottomSheetFlatList, BottomSheetModal, BottomSheetView, TouchableOpacity, type BottomSheetBackdropProps } from '@gorhom/bottom-sheet';
import { SafeAreaView } from 'react-native-safe-area-context';
import { Button, Text as PaperText } from 'react-native-paper';
import { listApplications, updateApplicationStatus, type Application, type ApplicationStatus } from '../../api/applicationApi';
import { useAuth } from '../../auth/AuthProvider';
import { theme } from '../../theme';

const STATUS_OPTIONS: { value: ApplicationStatus; label: string; hint: string }[] = [
  { value: 'evaluated', label: '已评估', hint: '看过机会，还没决定' },
  { value: 'applied', label: '已申请', hint: '已经投出简历' },
  { value: 'interviewing', label: '面试中', hint: '进入面试环节' },
  { value: 'offer', label: '已录用', hint: '拿到 offer' },
  { value: 'rejected', label: '未通过', hint: '流程终止' },
  { value: 'skipped', label: '暂不申请', hint: '先放一放' },
];
const STATUS_LABEL = Object.fromEntries(STATUS_OPTIONS.map((item) => [item.value, item.label])) as Record<ApplicationStatus, string>;

function renderBackdrop(props: BottomSheetBackdropProps) {
  return <BottomSheetBackdrop {...props} appearsOnIndex={0} disappearsOnIndex={-1} opacity={0.4} pressBehavior="close" />;
}

export default function ApplicationsRoute() {
  const { activeProfileId } = useAuth();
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
    catch (cause) { setError(cause instanceof Error ? cause.message : '暂时无法读取申请记录。'); }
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
      setError(cause instanceof Error ? cause.message : '更新申请阶段失败。');
      await Haptics.notificationAsync(Haptics.NotificationFeedbackType.Error);
    } finally {
      setBusyId(null);
      setSheetApp(null);
    }
  }

  return <SafeAreaView style={styles.safe} edges={['top']}>
    <ScrollView contentContainerStyle={styles.content} refreshControl={<RefreshControl refreshing={refreshing} onRefresh={() => void load(true)} tintColor={theme.colors.primary} />}>
      <Text style={styles.kicker}>JOB SEARCH</Text><Text style={styles.title}>求职申请</Text><Text style={styles.subtitle}>集中查看机会，并记录每次申请的进展。</Text>
      {error ? <View accessibilityRole="alert" style={styles.errorBox}><Text style={styles.errorText}>{error}</Text><Text accessibilityRole="button" onPress={() => void load()} style={styles.retryText}>重试</Text></View> : null}
      {loading ? <View style={styles.loading}><Text style={styles.muted}>正在读取申请…</Text></View> : null}
      {!loading && !activeProfileId ? <Empty title="先建立简历档案" body="上传简历并启用档案后，这里会显示相关申请记录。" /> : null}
      {!loading && activeProfileId && applications.length === 0 ? <Empty title="还没有申请记录" body="从网页端创建申请后，可以在这里更新进度。" /> : null}
      {!loading ? applications.map((application) => <View key={application.id} style={styles.card}>
        <View style={styles.cardTop}><View style={styles.cardCopy}><Text style={styles.company}>{application.company || '未填写公司'}</Text><Text style={styles.role}>{application.title || '未命名岗位'}</Text></View><View style={styles.currentStatus}><Text style={styles.currentStatusText}>{STATUS_LABEL[application.status ?? 'evaluated']}</Text></View></View>
        <Text style={styles.meta}>{application.applied_at ? `申请于 ${application.applied_at.slice(0, 10)}` : '申请日期未记录'}{application.follow_up_on ? `  ·  跟进 ${application.follow_up_on.slice(0, 10)}` : ''}</Text>
        {application.note ? <Text numberOfLines={3} style={styles.note}>{application.note}</Text> : null}
        <Button mode="outlined" compact onPress={() => openSheet(application)} disabled={busyId === application.id} style={styles.updateBtn}>
          {busyId === application.id ? '更新中…' : '更新阶段'}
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
        <PaperText variant="titleMedium" style={styles.sheetTitle}>更新到哪一步？</PaperText>
        <PaperText variant="bodySmall" style={styles.muted}>{sheetApp.company || '未填写公司'} · {sheetApp.title || '未命名岗位'}</PaperText>
      </BottomSheetView>
      <BottomSheetFlatList
        data={STATUS_OPTIONS}
        keyExtractor={(item) => item.value}
        renderItem={({ item }) => {
          const selected = (sheetApp.status ?? 'evaluated') === item.value;
          return <TouchableOpacity accessibilityRole="button" activeOpacity={0.7} onPress={() => void changeStatus(item.value)} style={[styles.sheetRow, selected && styles.sheetRowSelected]}>
            <View style={styles.sheetRowCopy}><Text style={[styles.sheetRowLabel, selected && styles.sheetRowLabelSelected]}>{item.label}</Text><Text style={styles.sheetRowHint}>{item.hint}</Text></View>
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
