import { useCallback, useEffect, useState } from 'react';
import * as DocumentPicker from 'expo-document-picker';
import * as Haptics from 'expo-haptics';
import { router } from 'expo-router';
import { Ionicons } from '@expo/vector-icons';
import { ActivityIndicator, Pressable, ScrollView, StyleSheet, Text, View } from 'react-native';
import { SegmentedButtons } from 'react-native-paper';
import Animated, { useAnimatedStyle, useSharedValue, withRepeat, withTiming } from 'react-native-reanimated';
import { SafeAreaView } from 'react-native-safe-area-context';
import { ApiError } from '../../api/client';
import { getProfile, listProfiles, uploadResume, type Profile, type ProfileListItem } from '../../api/profileApi';
import { getResumeVersionHtml } from '../../api/resumeApi';
import WebView from 'react-native-webview';
import { ProfileDetailSections } from '../../components/ProfileSections';
import { getSelectedVersionId, setSelectedVersionId, subscribeVersionSelection } from '../../profile/versionSelection';
import { useAuth } from '../../auth/AuthProvider';
import { rememberProfileName } from '../../auth/sessionCache';
import { useI18n, translate } from '../../i18n';
import type { Locale } from '../../i18n/types';
import { theme } from '../../theme';

const ACCEPTED_TYPES = [
  'application/pdf', 'application/msword', 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
  'text/plain', 'image/jpeg', 'image/png', 'image/webp',
];
const POLL_INTERVAL_MS = 5000;

export default function ProfileRoute() {
  const { activeProfileId, setActiveProfileId } = useAuth();
  const { t, locale, setLocale } = useI18n();
  const [profiles, setProfiles] = useState<ProfileListItem[]>([]);
  const [profile, setProfile] = useState<Profile | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  // The versions page writes this module variable when the user taps a row; the tab mirrors it
  // into state through the subscription, so "点击某个版本的简历，选中了之后，简历详情应该切换
  // 到对应的版本简历" works even when the tab was already mounted.
  const [versionId, setVersionId] = useState<string | null>(() => getSelectedVersionId());
  useEffect(() => subscribeVersionSelection(setVersionId), []);

  const refreshProfiles = useCallback(async () => {
    const result = await listProfiles();
    setProfiles(result.profiles);
    const id = result.active_profile_id ?? activeProfileId ?? result.profiles[0]?.id ?? null;
    if (!id) { setProfile(null); return; }
    if (id !== activeProfileId && !result.active_profile_id) setActiveProfileId(id);
    setProfile(await getProfile(id));
  }, [activeProfileId, setActiveProfileId]);

  const retryLoad = useCallback(async () => {
    setError(null);
    setLoading(true);
    try { await refreshProfiles(); }
    catch (cause) { setError(cause instanceof Error ? cause.message : t('profile.errorRead')); }
    finally { setLoading(false); }
  }, [refreshProfiles, t]);

  useEffect(() => {
    let mounted = true;
    listProfiles().then(async (result) => {
      if (!mounted) return;
      // The list carries name and date, so the page is usable the moment it lands. The detail
      // request is slow on this network; it fills the card in behind the list instead of
      // holding the whole screen on a spinner.
      setProfiles(result.profiles);
      setLoading(false);
      const known = result.profiles.find((item) => item.id === result.active_profile_id)?.contact_name;
      if (known) void rememberProfileName(known);
      const id = result.active_profile_id ?? activeProfileId ?? result.profiles[0]?.id ?? null;
      if (id) {
        if (id !== activeProfileId && !result.active_profile_id) setActiveProfileId(id);
        try {
          const detail = await getProfile(id);
          if (mounted) setProfile(detail);
        } catch (cause) {
          if (mounted) setError(cause instanceof Error ? cause.message : translate('profile.errorRead'));
        }
      }
    }).catch((cause: unknown) => {
      if (mounted) setError(cause instanceof Error ? cause.message : translate('profile.errorRead'));
    }).finally(() => { if (mounted) setLoading(false); });
    return () => { mounted = false; };
  }, [activeProfileId, setActiveProfileId]);

  useEffect(() => {
    const source = profile?.sources?.[0];
    if (!profile || !source || ['done', 'failed'].includes(source.parse_status.toLowerCase())) return;
    let cancelled = false;
    const timer = setTimeout(() => {
      getProfile(profile.id).then((next) => { if (!cancelled) setProfile(next); })
        .catch((cause: unknown) => { if (!cancelled) setError(cause instanceof Error ? cause.message : translate('profile.errorParseStatus')); });
    }, POLL_INTERVAL_MS);
    return () => { cancelled = true; clearTimeout(timer); };
  }, [profile]);

  async function chooseResume() {
    setError(null);
    try {
      const result = await DocumentPicker.getDocumentAsync({ type: ACCEPTED_TYPES, multiple: false, copyToCacheDirectory: true });
      if (result.canceled) return;
      const asset = result.assets[0];
      setBusy(true);
      const uploaded = await uploadResume({ uri: asset.uri, name: asset.name, size: asset.size, mimeType: asset.mimeType });
      setProfile(uploaded);
      setActiveProfileId(uploaded.id);
      await refreshProfiles();
      await Haptics.notificationAsync(Haptics.NotificationFeedbackType.Success);
    } catch (cause) {
      setError(cause instanceof ApiError ? cause.message : cause instanceof Error ? cause.message : t('profile.errorUpload'));
      await Haptics.notificationAsync(Haptics.NotificationFeedbackType.Error);
    } finally { setBusy(false); }
  }

  const source = profile?.sources?.[0];
  const parseState = source?.parse_status?.toLowerCase();
  return <SafeAreaView style={styles.safe} edges={['top']}><ScrollView contentContainerStyle={styles.content}>
    <Text style={styles.kicker}>{t('profile.kicker')}</Text><Text style={styles.title}>{t('profile.title')}</Text><Text style={styles.subtitle}>{t('profile.subtitle')}</Text>
    {error ? <View accessibilityRole="alert" style={styles.errorBox}><Text style={styles.errorText}>{error}</Text><Pressable accessibilityRole="button" onPress={() => void retryLoad()} style={styles.loadRetryAction}><Text style={styles.loadRetryText}>{t('common.retry')}</Text></Pressable></View> : null}
    {loading ? <View style={styles.loading}><ActivityIndicator color={theme.colors.primary} /><Text style={styles.muted}>{t('profile.reading')}</Text></View> : null}
    {!loading && !profile && profiles.length === 0 ? <View style={styles.empty}><View style={styles.fileIcon}><Text style={styles.fileIconText}>＋</Text></View><Text style={styles.cardTitle}>{t('profile.emptyTitle')}</Text><Text style={styles.cardBody}>{t('profile.emptyBody')}</Text><Pressable accessibilityRole="button" onPress={() => void chooseResume()} disabled={busy} style={[styles.primaryButton, busy && styles.dim]}>{busy ? <ActivityIndicator color="#FFFFFF" /> : <Text style={styles.primaryButtonText}>{t('profile.chooseResume')}</Text>}</Pressable></View> : null}
    {!loading && !profile && profiles.length > 0 ? <View style={styles.profileCard}><View style={styles.progress}><ActivityIndicator color={theme.colors.primary} /><View style={styles.progressCopy}><Text style={styles.progressTitle}>{t('profile.readingDetailTitle')}</Text><Text style={styles.muted}>{t('profile.readingDetailNote')}</Text></View></View></View> : null}
    {profile ? <>
      <View style={styles.profileCard}><View style={styles.profileTop}><View style={styles.profileAvatar}><Text style={styles.profileAvatarText}>{(profile.payload.contact.name || 'J').slice(0, 1)}</Text></View><View style={styles.profileHeadline}><Text style={styles.cardTitle}>{profile.payload.contact.name || t('profile.nameFallback')}</Text><Text style={styles.profileEmail}>{profile.payload.contact.email || t('profile.emailFallback')}</Text></View><View style={styles.statusPill}><Text style={styles.statusText}>{parseState === 'done' ? t('profile.statusDone') : parseState === 'failed' ? t('profile.statusRetry') : t('profile.statusProcessing')}</Text></View></View>
        {profile.payload.summary ? <Text style={styles.summary}>{profile.payload.summary}</Text> : null}
        <View style={styles.metrics}><Metric value={String(profile.payload.experiences?.length ?? 0)} label={t('profile.metricExperience')} /><Metric value={String(profile.payload.education?.length ?? 0)} label={t('profile.metricEducation')} /><Metric value={String(profile.payload.skills?.length ?? 0)} label={t('profile.metricSkills')} /></View>
        {parseState && !['done', 'failed'].includes(parseState) ? <View style={styles.progress}><ParseRing /><View style={styles.progressCopy}><Text style={styles.progressTitle}>{t('profile.parsingTitle')}</Text><Text style={styles.muted}>{t('profile.parsingNote')}</Text></View></View> : null}
        {parseState === 'failed' ? <View style={styles.failed}><Text style={styles.failedTitle}>{t('profile.failedTitle')}</Text><Text style={styles.failedText}>{source?.parse_error || t('profile.failedFallback')}</Text><Pressable accessibilityRole="button" onPress={() => void chooseResume()} style={styles.retry}><Text style={styles.retryText}>{t('profile.reupload')}</Text></Pressable></View> : null}
        {source?.file_name ? <View style={styles.source}><Text style={styles.sourceLabel}>{t('profile.lastUploaded')}</Text><Text numberOfLines={1} style={styles.sourceName}>{source.file_name}</Text></View> : null}
      </View>
      <Pressable accessibilityRole="button" onPress={() => void chooseResume()} disabled={busy} style={styles.secondaryButton}><Text style={styles.secondaryButtonText}>{busy ? t('profile.uploading') : t('profile.uploadAnother')}</Text></Pressable>
      <View style={styles.actions}>
        <ActionTile icon="create-outline" label={t('profile.actionEdit')} note={t('profile.actionEditNote')} onPress={() => router.push({ pathname: '/resume/edit', params: { id: profile.id } })} />
        <ActionTile icon="sparkles-outline" label={t('profile.actionElevate')} note={t('profile.actionElevateNote')} onPress={() => router.push({ pathname: '/resume/elevate', params: { id: profile.id } })} />
        <ActionTile icon="layers-outline" label={t('profile.actionVersions')} note={t('profile.actionVersionsNote')} onPress={() => router.push('/resume/versions')} />
        <ActionTile icon="chatbubbles-outline" label={t('profile.actionCoach')} note={t('profile.actionCoachNote')} onPress={() => router.push({ pathname: '/coach-chat', params: { roleId: 'resume-coach', profileId: profile.id } })} />
      </View>
      {/* When a version is selected, its rendered resume replaces the profile sections: the
          version IS the resume being shown. The close button clears the selection back to the
          confirmed profile content. */}
      {versionId ? (
        <View style={styles.versionBlock}>
          <View style={styles.versionBanner}>
            <View style={styles.versionBannerCopy}>
              <Text style={styles.versionBannerTitle}>{t('profile.versionBannerTitle')}</Text>
              <Text style={styles.versionBannerNote}>{t('profile.versionBannerNote')}</Text>
            </View>
            <Pressable accessibilityRole="button" accessibilityLabel={t('profile.versionBannerBackA11y')} onPress={() => { setVersionId(null); setSelectedVersionId(null); }} hitSlop={8} style={styles.versionBannerButton}>
              <Ionicons name="close" size={18} color={theme.colors.primary} />
            </Pressable>
          </View>
          <VersionContentView key={versionId} versionId={versionId} onFailed={(message) => setError(message)} />
        </View>
      ) : (
        <ProfileDetailSections payload={profile.payload} />
      )}
      {profiles.length > 1 ? (
        <Pressable accessibilityRole="button" onPress={() => router.push('/profile/list')} style={({ pressed }) => [styles.listEntry, pressed && styles.listEntryPressed]}>
          <View style={styles.listEntryCopy}>
            <Text style={styles.listEntryTitle}>{t('profile.otherProfiles', { count: profiles.length - 1 })}</Text>
            <Text style={styles.listEntryNote}>{t('profile.otherProfilesNote')}</Text>
          </View>
          <Ionicons name="chevron-forward" size={18} color={theme.colors.muted} />
        </Pressable>
      ) : null}
    </> : null}
    <Pressable accessibilityRole="button" onPress={() => router.push('/settings')} style={({ pressed }) => [styles.settingsEntry, pressed && styles.settingsEntryPressed]}>
      <View style={styles.settingsEntryIcon}><Ionicons name="settings-outline" size={19} color={theme.colors.primary} /></View>
      <View style={styles.settingsEntryCopy}>
        <Text style={styles.settingsEntryTitle}>{t('settings.entryTitle')}</Text>
        <Text style={styles.settingsEntryNote}>{t('settings.entryNote')}</Text>
      </View>
      <Ionicons name="chevron-forward" size={18} color={theme.colors.muted} />
    </Pressable>
    <View style={styles.languageCard}>
      <Text style={styles.languageTitle}>{t('settings.language')}</Text>
      <SegmentedButtons
        value={locale}
        onValueChange={(value) => setLocale(value as Locale)}
        buttons={[
          { value: 'zh', label: t('settings.languageChinese') },
          { value: 'en', label: t('settings.languageEnglish') },
        ]}
      />
    </View>
  </ScrollView></SafeAreaView>;
}/** Fetches one version's server-rendered HTML with the session cookie and hands it to a
 * WebView. The parent remounts it per selection (`key={versionId}`), so the fresh fetch always
 * starts from an empty state and the effect never has to reset anything. */
function VersionContentView({ versionId, onFailed }: { versionId: string; onFailed: (message: string) => void }) {
  const { t } = useI18n();
  const [html, setHtml] = useState<string | null>(null);

  useEffect(() => {
    let mounted = true;
    getResumeVersionHtml(versionId).then((value) => { if (mounted) setHtml(value); })
      .catch((cause: unknown) => { if (mounted) onFailed(cause instanceof Error ? cause.message : t('profile.versionLoadError')); });
    return () => { mounted = false; };
    // onFailed only fires once per failed fetch; the identity churn is not a fetch trigger.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [versionId]);

  if (!html) {
    return <View style={styles.versionLoading}><ActivityIndicator color={theme.colors.primary} /><Text style={styles.muted}>{t('profile.versionRendering')}</Text></View>;
  }
  return <View style={styles.versionFrame}>
    <WebView source={{ html }} javaScriptEnabled={false} originWhitelist={['*']} style={styles.versionWeb} startSizingFromViewportSize />
  </View>;
}

/** Indeterminate arc that rotates smoothly while the server parses the resume. */
function ParseRing() {
  const angle = useSharedValue(0);
  useEffect(() => { angle.value = withRepeat(withTiming(360, { duration: 1100 }), -1, false); }, [angle]);
  const style = useAnimatedStyle(() => ({ transform: [{ rotate: `${angle.value}deg` }] }));
  return <View style={styles.ringTrack}><Animated.View style={[styles.ringArc, style]} /></View>;
}

function ActionTile({ icon, label, note, onPress }: { icon: keyof typeof Ionicons.glyphMap; label: string; note: string; onPress: () => void }) {
  return <Pressable accessibilityRole="button" onPress={onPress} style={({ pressed }) => [styles.tile, pressed && styles.tilePressed]}>
    <Ionicons name={icon} size={19} color={theme.colors.primary} />
    <Text style={styles.tileLabel}>{label}</Text>
    <Text style={styles.tileNote}>{note}</Text>
  </Pressable>;
}

function Metric({ value, label }: { value: string; label: string }) { return <View style={styles.metric}><Text style={styles.metricValue}>{value}</Text><Text style={styles.metricLabel}>{label}</Text></View>; }
const styles = StyleSheet.create({
  safe: { flex: 1, backgroundColor: theme.colors.background }, content: { paddingHorizontal: 21, paddingTop: 16, paddingBottom: 30 },
  kicker: { color: theme.colors.primary, fontSize: 10, fontWeight: '800', letterSpacing: 1.8 }, title: { color: theme.colors.ink, fontSize: 28, fontWeight: '700', marginTop: 8 }, subtitle: { color: theme.colors.muted, fontSize: 13, lineHeight: 20, marginTop: 6, marginBottom: 20 },
  empty: { backgroundColor: theme.colors.surface, borderWidth: 1, borderColor: theme.colors.border, borderRadius: 20, alignItems: 'center', padding: 23, paddingVertical: 30 }, fileIcon: { width: 54, height: 54, borderRadius: 17, backgroundColor: theme.colors.primarySoft, alignItems: 'center', justifyContent: 'center', marginBottom: 15 }, fileIconText: { color: theme.colors.primary, fontSize: 28, fontWeight: '400' }, cardTitle: { color: theme.colors.ink, fontSize: 17, fontWeight: '700' }, cardBody: { color: theme.colors.muted, fontSize: 13, lineHeight: 20, textAlign: 'center', marginTop: 9 },
  primaryButton: { alignSelf: 'stretch', minHeight: 51, alignItems: 'center', justifyContent: 'center', backgroundColor: theme.colors.primary, borderRadius: 13, marginTop: 21 }, primaryButtonText: { color: '#FFFFFF', fontSize: 14, fontWeight: '700' }, dim: { opacity: 0.65 },
  profileCard: { backgroundColor: theme.colors.surface, borderWidth: 1, borderColor: theme.colors.border, borderRadius: 19, padding: 17 }, profileTop: { flexDirection: 'row', alignItems: 'center' }, profileAvatar: { width: 47, height: 47, borderRadius: 16, backgroundColor: theme.colors.primarySoft, alignItems: 'center', justifyContent: 'center' }, profileAvatarText: { color: theme.colors.primary, fontSize: 18, fontWeight: '800' }, profileHeadline: { flex: 1, marginLeft: 12 }, profileEmail: { color: theme.colors.muted, fontSize: 12, marginTop: 4 }, statusPill: { backgroundColor: '#F1F3F9', borderRadius: 20, paddingHorizontal: 10, paddingVertical: 6 }, statusText: { color: theme.colors.primary, fontSize: 10, fontWeight: '700' }, summary: { color: theme.colors.ink, fontSize: 13, lineHeight: 20, marginTop: 16 },
  ringTrack: { width: 34, height: 34, borderRadius: 17, borderWidth: 3, borderColor: '#D9D2FB' },
  ringArc: { position: 'absolute', width: 34, height: 34, borderRadius: 17, borderWidth: 3, borderColor: theme.colors.primary, borderRightColor: 'transparent', borderBottomColor: 'transparent' },
  metrics: { flexDirection: 'row', borderTopWidth: 1, borderTopColor: theme.colors.border, marginTop: 17, paddingTop: 15 }, metric: { flex: 1, alignItems: 'center' }, metricValue: { color: theme.colors.ink, fontSize: 19, fontWeight: '700' }, metricLabel: { color: theme.colors.muted, fontSize: 10, marginTop: 4 }, progress: { flexDirection: 'row', alignItems: 'center', gap: 12, backgroundColor: theme.colors.primarySoft, borderRadius: 13, padding: 13, marginTop: 15 }, progressCopy: { flex: 1, gap: 4 }, progressTitle: { color: theme.colors.ink, fontSize: 12, fontWeight: '700' }, muted: { color: theme.colors.muted, fontSize: 11 }, failed: { backgroundColor: '#FEF3F2', borderRadius: 13, padding: 13, marginTop: 15 }, failedTitle: { color: theme.colors.danger, fontSize: 13, fontWeight: '700' }, failedText: { color: '#7A271A', fontSize: 12, lineHeight: 18, marginTop: 6 }, retry: { alignSelf: 'flex-start', marginTop: 9, paddingVertical: 5 }, retryText: { color: theme.colors.danger, fontSize: 12, fontWeight: '700' }, source: { borderTopWidth: 1, borderTopColor: theme.colors.border, marginTop: 14, paddingTop: 12 }, sourceLabel: { color: theme.colors.muted, fontSize: 10, fontWeight: '700' }, sourceName: { color: theme.colors.ink, fontSize: 12, marginTop: 5 },
  actions: { flexDirection: 'row', gap: 9, marginTop: 10 },
  tile: { flex: 1, backgroundColor: theme.colors.surface, borderWidth: 1, borderColor: theme.colors.border, borderRadius: 14, padding: 12, gap: 5 },
  tilePressed: { opacity: 0.7, borderColor: theme.colors.primary },
  tileLabel: { color: theme.colors.ink, fontSize: 13, fontWeight: '700' },
  tileNote: { color: theme.colors.muted, fontSize: 10, lineHeight: 14 },
  secondaryButton: { minHeight: 49, alignItems: 'center', justifyContent: 'center', borderWidth: 1, borderColor: theme.colors.primary, borderRadius: 13, marginTop: 12 }, secondaryButtonText: { color: theme.colors.primary, fontSize: 13, fontWeight: '700' },
  listEntry: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', borderWidth: 1, borderColor: theme.colors.border, backgroundColor: theme.colors.surface, borderRadius: 13, paddingHorizontal: 15, paddingVertical: 14, marginTop: 12 },
  listEntryPressed: { opacity: 0.7 },
  listEntryCopy: { flex: 1, marginRight: 10 },
  listEntryTitle: { color: theme.colors.ink, fontSize: 13, fontWeight: '600' },
  listEntryNote: { color: theme.colors.muted, fontSize: 11, marginTop: 4 },
  versionBlock: { marginTop: 12 },
  versionBanner: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', backgroundColor: theme.colors.primarySoft, borderRadius: 13, paddingHorizontal: 14, paddingVertical: 11, marginBottom: 9 },
  versionBannerCopy: { flex: 1, marginRight: 8 },
  versionBannerTitle: { color: theme.colors.primary, fontSize: 12.5, fontWeight: '700' },
  versionBannerNote: { color: theme.colors.muted, fontSize: 11, marginTop: 3, lineHeight: 16 },
  versionBannerButton: { padding: 6 },
  versionFrame: { backgroundColor: theme.colors.surface, borderWidth: 1, borderColor: theme.colors.border, borderRadius: 14, overflow: 'hidden', height: 460 },
  versionWeb: { width: '100%', height: '100%' },
  versionLoading: { alignItems: 'center', gap: 10, paddingVertical: 40, backgroundColor: theme.colors.surface, borderRadius: 14, borderWidth: 1, borderColor: theme.colors.border },
  languageCard: { marginTop: 18, backgroundColor: theme.colors.surface, borderWidth: 1, borderColor: theme.colors.border, borderRadius: 14, padding: 14 },
  languageTitle: { color: theme.colors.ink, fontSize: 13, fontWeight: '700', marginBottom: 8 },
  settingsEntry: { flexDirection: 'row', alignItems: 'center', gap: 12, backgroundColor: theme.colors.surface, borderWidth: 1, borderColor: theme.colors.border, borderRadius: 14, paddingHorizontal: 14, paddingVertical: 13, marginTop: 18 },
  settingsEntryPressed: { opacity: 0.7, borderColor: theme.colors.primary },
  settingsEntryIcon: { width: 34, height: 34, borderRadius: 11, backgroundColor: theme.colors.primarySoft, alignItems: 'center', justifyContent: 'center' },
  settingsEntryCopy: { flex: 1 },
  settingsEntryTitle: { color: theme.colors.ink, fontSize: 13, fontWeight: '700' },
  settingsEntryNote: { color: theme.colors.muted, fontSize: 11, marginTop: 3 },
  loading: { alignItems: 'center', gap: 11, paddingVertical: 55 }, errorBox: { padding: 12, backgroundColor: '#FEF3F2', borderRadius: 12, marginBottom: 12 }, errorText: { color: theme.colors.danger, fontSize: 12, lineHeight: 18 },
  loadRetryAction: { alignSelf: 'flex-start', marginTop: 8, paddingVertical: 2 }, loadRetryText: { color: theme.colors.danger, fontSize: 12, fontWeight: '700' },
});
