import { useCallback, useEffect, useState } from 'react';
import { ActivityIndicator, Pressable, RefreshControl, ScrollView, StyleSheet, Text, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { listApplications, updateApplicationStatus, type Application, type ApplicationStatus } from '../../api/applicationApi';
import { useAuth } from '../../auth/AuthProvider';
import { theme } from '../../theme';

const STATUS_OPTIONS: { value: ApplicationStatus; label: string }[] = [
  { value: 'evaluated', label: '已评估' }, { value: 'skipped', label: '暂不申请' },
  { value: 'applied', label: '已申请' }, { value: 'interviewing', label: '面试中' },
  { value: 'rejected', label: '未通过' }, { value: 'offer', label: '已录用' },
];
const STATUS_LABEL = Object.fromEntries(STATUS_OPTIONS.map((item) => [item.value, item.label])) as Record<ApplicationStatus, string>;

export default function ApplicationsRoute() {
  const { activeProfileId } = useAuth();
  const [applications, setApplications] = useState<Application[]>([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [busyId, setBusyId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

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

  async function changeStatus(application: Application, status: ApplicationStatus) {
    if (!activeProfileId || status === (application.status ?? 'evaluated')) return;
    setBusyId(application.id); setError(null);
    try {
      const updated = await updateApplicationStatus(activeProfileId, application.id, status);
      setApplications((current) => current.map((item) => item.id === updated.id ? updated : item));
    } catch (cause) { setError(cause instanceof Error ? cause.message : '更新申请阶段失败。'); }
    finally { setBusyId(null); }
  }

  return <SafeAreaView style={styles.safe} edges={['top']}><ScrollView contentContainerStyle={styles.content} refreshControl={<RefreshControl refreshing={refreshing} onRefresh={() => void load(true)} tintColor={theme.colors.primary} />}>
    <Text style={styles.kicker}>JOB SEARCH</Text><Text style={styles.title}>求职申请</Text><Text style={styles.subtitle}>集中查看机会，并记录每次申请的进展。</Text>
    {error ? <View accessibilityRole="alert" style={styles.errorBox}><Text style={styles.errorText}>{error}</Text><Pressable onPress={() => void load()}><Text style={styles.retryText}>重试</Text></Pressable></View> : null}
    {loading ? <View style={styles.loading}><ActivityIndicator color={theme.colors.primary} /><Text style={styles.muted}>正在读取申请…</Text></View> : null}
    {!loading && !activeProfileId ? <Empty title="先建立简历档案" body="上传简历并启用档案后，这里会显示相关申请记录。" /> : null}
    {!loading && activeProfileId && applications.length === 0 ? <Empty title="还没有申请记录" body="从网页端创建申请后，可以在这里更新进度。" /> : null}
    {!loading ? applications.map((application) => <View key={application.id} style={styles.card}>
      <View style={styles.cardTop}><View style={styles.cardCopy}><Text style={styles.company}>{application.company || '未填写公司'}</Text><Text style={styles.role}>{application.title || '未命名岗位'}</Text></View><View style={styles.currentStatus}><Text style={styles.currentStatusText}>{STATUS_LABEL[application.status ?? 'evaluated']}</Text></View></View>
      <Text style={styles.meta}>{application.applied_at ? `申请于 ${application.applied_at.slice(0, 10)}` : '申请日期未记录'}{application.follow_up_on ? `  ·  跟进 ${application.follow_up_on.slice(0, 10)}` : ''}</Text>
      {application.note ? <Text numberOfLines={3} style={styles.note}>{application.note}</Text> : null}
      <Text style={styles.updateLabel}>更新阶段</Text>
      <View style={styles.options}>{STATUS_OPTIONS.map((option) => {
        const selected = (application.status ?? 'evaluated') === option.value;
        return <Pressable key={option.value} accessibilityRole="button" accessibilityState={{ selected, disabled: busyId === application.id }} disabled={busyId === application.id} onPress={() => void changeStatus(application, option.value)} style={[styles.option, selected && styles.optionSelected, busyId === application.id && styles.dim]}><Text style={[styles.optionText, selected && styles.optionTextSelected]}>{option.label}</Text></Pressable>;
      })}</View>
      {busyId === application.id ? <ActivityIndicator style={styles.inlineLoading} size="small" color={theme.colors.primary} /> : null}
    </View>) : null}
  </ScrollView></SafeAreaView>;
}

function Empty({ title, body }: { title: string; body: string }) {
  return <View style={styles.empty}><View style={styles.icon}><Text style={styles.iconText}>↗</Text></View><Text style={styles.emptyTitle}>{title}</Text><Text style={styles.emptyBody}>{body}</Text></View>;
}

const styles = StyleSheet.create({
  safe: { flex: 1, backgroundColor: theme.colors.background }, content: { paddingHorizontal: 21, paddingTop: 16, paddingBottom: 32 },
  kicker: { color: theme.colors.primary, fontSize: 10, fontWeight: '800', letterSpacing: 1.8 }, title: { color: theme.colors.ink, fontSize: 28, fontWeight: '700', marginTop: 8 }, subtitle: { color: theme.colors.muted, fontSize: 13, lineHeight: 20, marginTop: 6, marginBottom: 19 },
  card: { backgroundColor: theme.colors.surface, borderWidth: 1, borderColor: theme.colors.border, borderRadius: 18, padding: 16, marginBottom: 11 }, cardTop: { flexDirection: 'row', alignItems: 'flex-start' }, cardCopy: { flex: 1 }, company: { color: theme.colors.ink, fontSize: 16, fontWeight: '700' }, role: { color: theme.colors.muted, fontSize: 13, marginTop: 4 }, currentStatus: { backgroundColor: theme.colors.primarySoft, borderRadius: 20, paddingHorizontal: 10, paddingVertical: 6, marginLeft: 9 }, currentStatusText: { color: theme.colors.primary, fontSize: 10, fontWeight: '700' }, meta: { color: theme.colors.muted, fontSize: 11, marginTop: 13 }, note: { color: theme.colors.ink, fontSize: 12, lineHeight: 18, marginTop: 10 }, updateLabel: { color: theme.colors.muted, fontSize: 10, fontWeight: '700', marginTop: 15, marginBottom: 8 }, options: { flexDirection: 'row', flexWrap: 'wrap', gap: 7 }, option: { borderWidth: 1, borderColor: theme.colors.border, borderRadius: 20, paddingHorizontal: 10, paddingVertical: 7 }, optionSelected: { backgroundColor: theme.colors.primary, borderColor: theme.colors.primary }, optionText: { color: theme.colors.muted, fontSize: 10, fontWeight: '600' }, optionTextSelected: { color: '#FFFFFF' }, dim: { opacity: 0.55 }, inlineLoading: { alignSelf: 'flex-start', marginTop: 9 },
  empty: { alignItems: 'center', backgroundColor: theme.colors.surface, borderWidth: 1, borderColor: theme.colors.border, borderRadius: 20, padding: 24, marginTop: 4 }, icon: { width: 48, height: 48, borderRadius: 15, backgroundColor: theme.colors.primarySoft, alignItems: 'center', justifyContent: 'center', marginBottom: 14 }, iconText: { color: theme.colors.primary, fontSize: 23, fontWeight: '700' }, emptyTitle: { color: theme.colors.ink, fontSize: 16, fontWeight: '700' }, emptyBody: { color: theme.colors.muted, fontSize: 12, lineHeight: 19, textAlign: 'center', marginTop: 7 },
  loading: { alignItems: 'center', gap: 10, paddingVertical: 50 }, muted: { color: theme.colors.muted, fontSize: 12 }, errorBox: { backgroundColor: '#FEF3F2', borderRadius: 12, padding: 13, marginBottom: 12 }, errorText: { color: theme.colors.danger, fontSize: 12, lineHeight: 18 }, retryText: { color: theme.colors.danger, fontSize: 12, fontWeight: '700', marginTop: 8 },
});
