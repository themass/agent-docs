import { useCallback, useEffect, useState } from 'react';
import * as Haptics from 'expo-haptics';
import { router } from 'expo-router';
import { Ionicons } from '@expo/vector-icons';
import { ActivityIndicator, Pressable, ScrollView, StyleSheet, Text, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { activateProfile, listProfiles, type ProfileListItem } from '../../api/profileApi';
import { useAuth } from '../../auth/AuthProvider';
import { useI18n, translate } from '../../i18n';
import { theme } from '../../theme';

/**
 * All the user's profiles on their own page. The 简历 tab used to list the other profiles under
 * the current one, which made the tab read like a switcher instead of a place to read the resume
 * the user is working on. Here switching is the point of the screen, so each row can carry the
 * information needed to choose: name, what it is about, and when it last changed.
 */
export default function ProfileListRoute() {
  const { setActiveProfileId } = useAuth();
  const { t } = useI18n();
  const [profiles, setProfiles] = useState<ProfileListItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [switchingId, setSwitchingId] = useState<string | null>(null);
  const busy = switchingId !== null;

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const result = await listProfiles();
      setProfiles(result.profiles);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : translate('profileList.errorRead'));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    const timer = setTimeout(() => { void load(); }, 0);
    return () => clearTimeout(timer);
  }, [load]);

  const selectProfile = useCallback(async (id: string) => {
    if (busy) return;
    setError(null);
    // Feedback first: activation takes seconds on this network, and the row marked switching is
    // the answer to the tap.
    setSwitchingId(id);
    await Haptics.selectionAsync();
    try {
      await activateProfile(id);
      setActiveProfileId(id);
      setProfiles((current) => current.map((item) => ({ ...item, is_active: item.id === id })));
      setSwitchingId(null);
      await Haptics.notificationAsync(Haptics.NotificationFeedbackType.Success);
      router.back();
    } catch (cause) {
      setSwitchingId(null);
      setError(cause instanceof Error ? cause.message : t('profileList.errorSwitch'));
      await Haptics.notificationAsync(Haptics.NotificationFeedbackType.Error);
    }
  }, [busy, setActiveProfileId, t]);

  return (
    <SafeAreaView style={styles.safe} edges={['top', 'bottom']}>
      <View style={styles.header}>
        <Pressable accessibilityRole="button" onPress={() => router.back()} hitSlop={12} style={styles.back}>
          <Ionicons name="chevron-back" size={22} color={theme.colors.ink} />
        </Pressable>
        <Text style={styles.title}>{t('profileList.title')}</Text>
      </View>
      <ScrollView contentContainerStyle={styles.content}>
        <Text style={styles.subtitle}>{t('profileList.subtitle')}</Text>
        {error ? <View accessibilityRole="alert" style={styles.errorBox}><Text style={styles.errorText}>{error}</Text><Pressable accessibilityRole="button" onPress={() => void load()} style={styles.retryAction}><Text style={styles.retryText}>{t('common.retry')}</Text></Pressable></View> : null}
        {loading ? <View style={styles.loading}><ActivityIndicator color={theme.colors.primary} /><Text style={styles.muted}>{t('profileList.reading')}</Text></View> : null}
        {!loading && profiles.length === 0 ? <Text style={styles.muted}>{t('profileList.empty')}</Text> : null}
        {profiles.map((item) => {
          const switching = switchingId === item.id;
          return (
            <Pressable
              key={item.id}
              accessibilityRole="button"
              disabled={busy}
              onPress={() => void selectProfile(item.id)}
              style={({ pressed }) => [styles.row, pressed && styles.rowPressed, item.is_active && styles.rowActive, switching && styles.rowSwitching]}
            >
              <View style={styles.rowCopy}>
                <View style={styles.rowTitleLine}>
                  <Text style={styles.rowTitle}>{item.contact_name || t('profileList.unnamed')}</Text>
                  {item.is_active ? <View style={styles.activePill}><Text style={styles.activePillText}>{t('profileList.current')}</Text></View> : null}
                </View>
                {item.summary_text ? <Text numberOfLines={2} style={styles.rowSummary}>{item.summary_text}</Text> : null}
                <Text style={styles.rowMeta}>
                  {switching ? t('profileList.switching') : `${t('profileList.updatedAt', { date: item.updated_at.slice(0, 10) })}${item.status && item.status !== 'active' ? ` · ${item.status}` : ''}`}
                </Text>
              </View>
              {switching ? <ActivityIndicator color={theme.colors.primary} /> : <Ionicons name={item.is_active ? 'checkmark' : 'chevron-forward'} size={18} color={item.is_active ? theme.colors.primary : theme.colors.muted} />}
            </Pressable>
          );
        })}
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safe: { flex: 1, backgroundColor: theme.colors.background },
  header: { flexDirection: 'row', alignItems: 'center', gap: 6, paddingHorizontal: 14, paddingVertical: 10, backgroundColor: theme.colors.background },
  back: { width: 32, height: 32, alignItems: 'center', justifyContent: 'center' },
  title: { color: theme.colors.ink, fontSize: 18, fontWeight: '700' },
  content: { paddingHorizontal: 21, paddingBottom: 30 },
  subtitle: { color: theme.colors.muted, fontSize: 12.5, lineHeight: 19, marginBottom: 14 },
  row: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', borderWidth: 1, borderColor: theme.colors.border, backgroundColor: theme.colors.surface, borderRadius: 14, paddingHorizontal: 15, paddingVertical: 14, marginBottom: 9 },
  rowPressed: { opacity: 0.7 },
  rowActive: { borderColor: theme.colors.primary },
  rowSwitching: { borderColor: theme.colors.primary, backgroundColor: theme.colors.primarySoft },
  rowCopy: { flex: 1, marginRight: 10 },
  rowTitleLine: { flexDirection: 'row', alignItems: 'center', gap: 8 },
  rowTitle: { color: theme.colors.ink, fontSize: 14, fontWeight: '700', flexShrink: 1 },
  activePill: { backgroundColor: theme.colors.primarySoft, borderRadius: 8, paddingHorizontal: 7, paddingVertical: 3 },
  activePillText: { color: theme.colors.primary, fontSize: 10, fontWeight: '700' },
  rowSummary: { color: theme.colors.muted, fontSize: 12, lineHeight: 18, marginTop: 6 },
  rowMeta: { color: theme.colors.muted, fontSize: 11, marginTop: 7 },
  loading: { alignItems: 'center', gap: 11, paddingVertical: 45 },
  muted: { color: theme.colors.muted, fontSize: 12 },
  errorBox: { padding: 12, backgroundColor: '#FEF3F2', borderRadius: 12, marginBottom: 12 },
  errorText: { color: theme.colors.danger, fontSize: 12, lineHeight: 18 },
  retryAction: { alignSelf: 'flex-start', marginTop: 8, paddingVertical: 2 },
  retryText: { color: theme.colors.danger, fontSize: 12, fontWeight: '700' },
});
