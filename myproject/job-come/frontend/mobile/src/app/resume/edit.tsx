import { useCallback, useEffect, useState } from 'react';
import { Alert, KeyboardAvoidingView, ScrollView, StyleSheet, Text, View } from 'react-native';
import { usePreventRemove, Stack, router, useLocalSearchParams } from 'expo-router';
import * as Haptics from 'expo-haptics';
import { Button, Dialog, Portal, Text as PaperText } from 'react-native-paper';
import { ApiError } from '../../api/client';
import { getProfile, updateProfilePayload, type Profile } from '../../api/profileApi';
import {
  acknowledgeSave, cleanProfileDraft, createProfileDraft, draftIsDirty, newEntityId,
  receiveProfile, samePayload, type ProfileDraft,
} from '../../profile/profileDraft';
import {
  ContactFields, EducationEditor, ExperienceEditor, ProjectEditor, SkillEditor, SummaryField,
} from '../../components/ProfileEditorSections';
import { useAuth } from '../../auth/AuthProvider';
import { useI18n, translate } from '../../i18n';
import { theme } from '../../theme';

/**
 * Full-payload profile editor. The previous version only touched name/email/phone/location/
 * summary, which is why the user saw "修改档案怎么内容是空的" — everything a resume is made of
 * (experiences, projects, education, skills) was unreachable on the phone. The server takes the
 * whole payload back with `expected_version`, so untouched sections travel through `draft.payload`
 * untouched, and a stale write is refused (409 version_conflict) instead of overwriting a newer
 * copy from another device.
 */
export default function ResumeEditRoute() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const { activeProfileId } = useAuth();
  const { t } = useI18n();
  const profileId = id ?? activeProfileId ?? '';

  const [draft, setDraft] = useState<ProfileDraft | null>(null);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [saveError, setSaveError] = useState<string | null>(null);
  const [conflictProfile, setConflictProfile] = useState<Profile | null>(null);

  const dirty = draft ? draftIsDirty(draft) : false;

  const load = useCallback(async () => {
    if (!profileId) return;
    try {
      const detail = await getProfile(profileId);
      setLoadError(null);
      setDraft((current) => current ? receiveProfile(current, detail) : createProfileDraft(detail));
    } catch (cause) { setLoadError(cause instanceof Error ? cause.message : translate('edit.errorLoad')); }
    finally { setLoading(false); }
  }, [profileId]);

  useEffect(() => {
    const timer = setTimeout(() => { void load(); }, 0);
    return () => clearTimeout(timer);
  }, [load]);

  const patchPayload = useCallback((fn: (payload: NonNullable<ProfileDraft>['payload']) => NonNullable<ProfileDraft>['payload']) => {
    setDraft((current) => current ? { ...current, payload: fn(current.payload) } : current);
    setSaveError(null);
  }, []);

  async function save(withVersion: number) {
    if (!draft || !dirty) return;
    setSaveError(null);
    setBusy(true);
    const submitted = cleanProfileDraft(draft.payload);
    try {
      const saved = await updateProfilePayload(draft.base.id, submitted, withVersion);
      const next = acknowledgeSave(draft, submitted, saved);
      setDraft(next);
      await Haptics.notificationAsync(Haptics.NotificationFeedbackType.Success);
      router.back();
    } catch (cause) {
      if (cause instanceof ApiError && (cause.status === 409 || cause.code === 'version_conflict')) {
        // The profile moved while we were typing (another device, the web app, or the agent).
        // A read may also re-sign the photo URL — that is not a real edit, so adopt it and
        // retry once instead of frightening the user over a changed link.
        const latest = await getProfile(profileId).catch(() => null);
        if (latest && !samePayload(latest.payload, cleanProfileDraft(draft.payload))) {
          const adopted = receiveProfile(draft, latest);
          if (!adopted.conflict) {
            setDraft(adopted);
            void save(adopted.base.version);
            return;
          }
        }
        setConflictProfile(latest ?? draft.conflict);
      } else {
        setSaveError(cause instanceof Error ? cause.message : t('edit.saveError'));
        await Haptics.notificationAsync(Haptics.NotificationFeedbackType.Error);
      }
    } finally { setBusy(false); }
  }

  function adoptLatest() {
    const source = conflictProfile ?? draft?.conflict ?? draft?.base ?? null;
    if (!source) return;
    setDraft(createProfileDraft(source));
    setConflictProfile(null);
    setSaveError(null);
  }

  // Typed-then-abandoned is the loss the web app guards against; the phone equivalent is the
  // back gesture, not a beforeunload.
  usePreventRemove(dirty && !busy, ({ repeat }) => {
    Alert.alert(t('edit.discardTitle'), t('edit.discardBody'), [
      { text: t('edit.keepEditing'), style: 'cancel' },
      {
        text: t('edit.discard'), style: 'destructive',
        onPress: () => {
          if (!draft) return;
          setDraft((current) => current ? createProfileDraft(current.conflict ?? current.base) : current);
          repeat();
        },
      },
    ]);
  });

  return <>
    <Stack.Screen options={{ headerShown: true, title: t('edit.headerTitle'), headerBackTitle: t('common.back') }} />
    <KeyboardAvoidingView style={styles.flex} behavior="padding">
      <ScrollView contentContainerStyle={styles.content} keyboardShouldPersistTaps="handled">
        {loading ? <View style={styles.loading}><Text style={styles.muted}>{t('edit.reading')}</Text></View> : null}
        {!loading && loadError ? <View style={styles.notice}><Text style={styles.noticeText}>{loadError}</Text><Button mode="text" onPress={() => { setLoading(true); void load(); }}>{t('common.retry')}</Button></View> : null}
        {!loading && draft ? <>
          <Text style={styles.hint}>{t('edit.hint')}</Text>
          <ContactFields payload={draft.payload} patch={patchPayload} />
          <SummaryField payload={draft.payload} patch={patchPayload} />
          <ExperienceEditor
            payload={draft.payload}
            patch={patchPayload}
            onAdd={() => patchPayload((p) => ({
              ...p,
              experiences: [{
                id: newEntityId('exp'), company: '', title: '', start_date: '', end_date: null,
                location: null, scope: null, highlights: [''], skills: [],
              }, ...(p.experiences ?? [])],
            }))}
          />
          <ProjectEditor
            payload={draft.payload}
            patch={patchPayload}
            onAdd={() => patchPayload((p) => ({
              ...p,
              projects: [...(p.projects ?? []), {
                id: newEntityId('proj'), name: '', role: null, start_date: null, end_date: null,
                description: null, scope: null, highlights: [''],
              }],
            }))}
          />
          <EducationEditor
            payload={draft.payload}
            patch={patchPayload}
            onAdd={() => patchPayload((p) => ({
              ...p,
              education: [...(p.education ?? []), {
                id: newEntityId('edu'), school: '', degree: null, major: null,
                start_date: null, end_date: null,
              }],
            }))}
          />
          <SkillEditor
            payload={draft.payload}
            patch={patchPayload}
            onAdd={() => patchPayload((p) => ({ ...p, skills: [...(p.skills ?? []), { name: '', level: null, evidence: [] }] }))}
          />
          {saveError ? <View style={styles.notice}><Text style={styles.noticeText}>{saveError}</Text></View> : null}
          <Button
            mode="contained"
            style={styles.saveButton}
            buttonColor={theme.colors.primary}
            disabled={!dirty || busy}
            loading={busy}
            onPress={() => void save(draft!.base.version)}
          >
            {busy ? t('edit.saving') : t('edit.save')}
          </Button>
          <View style={styles.tipRow}><Text style={styles.tip}>{t('edit.tip')}</Text></View>
        </> : null}
      </ScrollView>
      <Portal>
        <Dialog visible={conflictProfile !== null} onDismiss={() => setConflictProfile(null)}>
          <Dialog.Title>{t('edit.conflictTitle')}</Dialog.Title>
          <Dialog.Content>
            <PaperText style={styles.conflictText}>
              {t('edit.conflictBody')}
            </PaperText>
          </Dialog.Content>
          <Dialog.Actions>
            <Button onPress={() => setConflictProfile(null)}>{t('edit.conflictDismiss')}</Button>
            <Button onPress={() => adoptLatest()}>{t('edit.conflictAdopt')}</Button>
          </Dialog.Actions>
        </Dialog>
      </Portal>
    </KeyboardAvoidingView>
  </>;
}

const styles = StyleSheet.create({
  flex: { flex: 1, backgroundColor: theme.colors.background },
  content: { padding: 20, paddingBottom: 40 },
  loading: { alignItems: 'center', paddingVertical: 50 },
  hint: { color: theme.colors.muted, fontSize: 12.5, lineHeight: 19, marginBottom: 6 },
  saveButton: { marginTop: 24, minHeight: 50 },
  notice: { backgroundColor: '#FEF3F2', borderRadius: 12, padding: 12, marginTop: 14, gap: 6 },
  noticeText: { color: theme.colors.danger, fontSize: 12, lineHeight: 18 },
  tipRow: { flexDirection: 'row', gap: 8, alignItems: 'flex-start', marginTop: 18 },
  tip: { flex: 1, color: theme.colors.muted, fontSize: 12, lineHeight: 18 },
  conflictText: { color: theme.colors.ink, fontSize: 13, lineHeight: 20 },
  muted: { color: theme.colors.muted, fontSize: 12 },
});
