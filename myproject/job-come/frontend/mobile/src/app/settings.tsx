import { useEffect, useState } from 'react';
import Constants from 'expo-constants';
import { router, Stack } from 'expo-router';
import { Ionicons } from '@expo/vector-icons';
import { Alert, KeyboardAvoidingView, Pressable, ScrollView, StyleSheet, Text, View } from 'react-native';
import { Button, Icon, SegmentedButtons, Switch, TextInput as PaperTextInput } from 'react-native-paper';
import { ApiError } from '../api/client';
import { deleteAccount } from '../auth/authApi';
import { useAuth } from '../auth/AuthProvider';
import { useI18n } from '../i18n';
import type { Locale, MessageKey } from '../i18n/types';
import {
  disablePush, enablePush, isPushEnabled, pushAvailability, type PushAvailability,
} from '../notifications/push';
import { theme } from '../theme';

type LegalDoc = 'privacy' | 'terms' | 'membership-terms';

const LEGAL_ROWS: { doc: LegalDoc; labelKey: MessageKey }[] = [
  { doc: 'privacy', labelKey: 'settings.privacy' },
  { doc: 'terms', labelKey: 'settings.terms' },
  { doc: 'membership-terms', labelKey: 'settings.membershipTerms' },
];

export default function SettingsRoute() {
  const { t, locale, setLocale } = useI18n();
  const { logout, clearSession } = useAuth();

  const [availability, setAvailability] = useState<PushAvailability>('unavailable');
  const [pushEnabled, setPushEnabled] = useState(false);
  const [pushBusy, setPushBusy] = useState<'on' | 'off' | null>(null);
  const [pushNote, setPushNote] = useState<string | null>(null);

  const [password, setPassword] = useState('');
  const [revealed, setRevealed] = useState(false);
  const [deleteError, setDeleteError] = useState<string | null>(null);
  const [deleting, setDeleting] = useState(false);

  useEffect(() => {
    let mounted = true;
    void (async () => {
      const [state, enabled] = await Promise.all([pushAvailability(), isPushEnabled()]);
      if (!mounted) return;
      setAvailability(state);
      setPushEnabled(enabled);
    })();
    return () => { mounted = false; };
  }, []);

  async function togglePush(next: boolean) {
    if (pushBusy) return;
    setPushNote(null);
    setPushBusy(next ? 'on' : 'off');
    try {
      if (!next) {
        setPushEnabled(false);
        const result = await disablePush();
        if (result.warning) setPushNote(t('settings.pushDisableWarning'));
        return;
      }
      const result = await enablePush();
      if (result.ok) { setPushEnabled(true); return; }
      setPushEnabled(false);
      if (result.reason === 'denied') {
        setAvailability('denied');
        Alert.alert(t('settings.notificationsSection'), t('settings.pushDenied'));
      } else if (result.reason === 'unavailable') {
        setAvailability('unavailable');
        Alert.alert(t('settings.pushEnableErrorTitle'), t('settings.pushUnavailable'));
      } else {
        Alert.alert(t('settings.pushEnableErrorTitle'), t('settings.pushErrorGeneric'));
      }
    } finally {
      setPushBusy(null);
    }
  }

  function confirmDelete() {
    if (deleting) return;
    if (!password) { setDeleteError(t('settings.deletePasswordRequired')); return; }
    setDeleteError(null);
    Alert.alert(t('settings.deleteConfirmTitle'), t('settings.deleteConfirmBody'), [
      { text: t('settings.deleteCancel'), style: 'cancel' },
      { text: t('settings.deleteConfirm'), style: 'destructive', onPress: () => void runDelete() },
    ]);
  }

  async function runDelete() {
    setDeleting(true);
    setDeleteError(null);
    try {
      await deleteAccount(password);
      setPassword('');
      await clearSession();
      router.replace('/login');
    } catch (cause) {
      if (cause instanceof ApiError && cause.status === 400) setDeleteError(t('settings.deleteWrongPassword'));
      else setDeleteError(cause instanceof Error ? cause.message : t('settings.deleteFailed'));
    } finally {
      setDeleting(false);
      setPassword('');
    }
  }

  async function signOut() {
    await logout();
    router.replace('/login');
  }

  const pushHint = availability === 'unavailable'
    ? t('settings.pushUnavailable')
    : availability === 'denied'
      ? t('settings.pushDenied')
      : t('settings.pushBody');
  const version = Constants.expoConfig?.version;

  return <>
    <Stack.Screen options={{ headerShown: true, title: t('settings.title'), headerBackTitle: t('common.back') }} />
    <KeyboardAvoidingView style={styles.flex} behavior="padding">
      <ScrollView contentContainerStyle={styles.content} keyboardShouldPersistTaps="handled">
        <Text style={styles.sectionLabel}>{t('settings.language')}</Text>
        <View style={styles.card}>
          <SegmentedButtons
            value={locale}
            onValueChange={(value) => setLocale(value as Locale)}
            buttons={[
              { value: 'zh', label: t('settings.languageChinese') },
              { value: 'en', label: t('settings.languageEnglish') },
            ]}
          />
          <Text style={styles.hint}>{t('settings.languageHint')}</Text>
        </View>

        <Text style={styles.sectionLabel}>{t('settings.notificationsSection')}</Text>
        <View style={styles.card}>
          <View style={styles.switchRow}>
            <View style={styles.switchCopy}>
              <Text style={styles.rowTitle}>{t('settings.pushTitle')}</Text>
              <Text style={styles.hint}>{pushHint}</Text>
            </View>
            <Switch
              value={pushEnabled}
              disabled={availability !== 'available' || pushBusy !== null}
              onValueChange={(value) => void togglePush(value)}
              color={theme.colors.primary}
            />
          </View>
          {pushBusy === 'on' ? <Text style={styles.muted}>{t('settings.pushEnabling')}</Text> : null}
          {pushNote ? <Text style={styles.warning}>{pushNote}</Text> : null}
        </View>

        <Text style={styles.sectionLabel}>{t('settings.legalSection')}</Text>
        <View style={styles.cardTight}>
          {LEGAL_ROWS.map((row, index) => (
            <Pressable
              key={row.doc}
              accessibilityRole="button"
              onPress={() => router.push({ pathname: '/legal', params: { doc: row.doc } })}
              style={({ pressed }) => [styles.linkRow, index > 0 && styles.linkRowDivided, pressed && styles.pressed]}
            >
              <Text style={styles.rowTitle}>{t(row.labelKey)}</Text>
              <Ionicons name="chevron-forward" size={18} color={theme.colors.muted} />
            </Pressable>
          ))}
        </View>

        <Text style={styles.sectionLabel}>{t('settings.accountSection')}</Text>
        <View style={styles.card}>
          <Text style={styles.rowTitle}>{t('settings.deleteTitle')}</Text>
          <Text style={styles.hint}>{t('settings.deleteBody')}</Text>
          <PaperTextInput
            mode="outlined"
            label={t('settings.deletePasswordLabel')}
            value={password}
            onChangeText={(value) => { setPassword(value); setDeleteError(null); }}
            placeholder={t('settings.deletePasswordPlaceholder')}
            secureTextEntry={!revealed}
            autoComplete="current-password"
            style={styles.passwordInput}
            right={<PaperTextInput.Icon icon={() => <Icon source={revealed ? 'eye-off-outline' : 'eye-outline'} size={22} color={theme.colors.muted} />} onPress={() => setRevealed((value) => !value)} />}
          />
          {deleteError ? <Text accessibilityRole="alert" style={styles.error}>{deleteError}</Text> : null}
          <Button
            mode="contained"
            buttonColor={theme.colors.danger}
            loading={deleting}
            disabled={deleting || !password}
            onPress={confirmDelete}
            style={styles.deleteButton}
          >
            {deleting ? t('settings.deleting') : t('settings.deleteButton')}
          </Button>
          <Pressable accessibilityRole="button" onPress={() => void signOut()} style={({ pressed }) => [styles.signOutRow, pressed && styles.pressed]}>
            <Ionicons name="log-out-outline" size={18} color={theme.colors.primary} />
            <Text style={styles.signOutText}>{t('settings.signOut')}</Text>
          </Pressable>
        </View>

        {version ? <Text style={styles.version}>{t('settings.appVersion', { version })}</Text> : null}
      </ScrollView>
    </KeyboardAvoidingView>
  </>;
}

const styles = StyleSheet.create({
  flex: { flex: 1, backgroundColor: theme.colors.background },
  content: { padding: 20, paddingBottom: 40 },
  sectionLabel: { color: theme.colors.muted, fontSize: 11, fontWeight: '800', letterSpacing: 1.2, marginTop: 18, marginBottom: 8, textTransform: 'uppercase' },
  card: { backgroundColor: theme.colors.surface, borderWidth: 1, borderColor: theme.colors.border, borderRadius: 16, padding: 15, gap: 8 },
  cardTight: { backgroundColor: theme.colors.surface, borderWidth: 1, borderColor: theme.colors.border, borderRadius: 16, paddingHorizontal: 15 },
  switchRow: { flexDirection: 'row', alignItems: 'center', gap: 12 },
  switchCopy: { flex: 1, gap: 5 },
  rowTitle: { color: theme.colors.ink, fontSize: 14, fontWeight: '700' },
  hint: { color: theme.colors.muted, fontSize: 12, lineHeight: 18 },
  muted: { color: theme.colors.muted, fontSize: 12 },
  warning: { color: theme.colors.warning, fontSize: 12, lineHeight: 18 },
  linkRow: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', paddingVertical: 14 },
  linkRowDivided: { borderTopWidth: 1, borderTopColor: theme.colors.border },
  pressed: { opacity: 0.65 },
  passwordInput: { marginTop: 4, backgroundColor: theme.colors.background },
  error: { color: theme.colors.danger, fontSize: 12, lineHeight: 18 },
  deleteButton: { marginTop: 4, borderRadius: 12 },
  signOutRow: { flexDirection: 'row', alignItems: 'center', justifyContent: 'center', gap: 8, paddingVertical: 13, marginTop: 4, borderTopWidth: 1, borderTopColor: theme.colors.border },
  signOutText: { color: theme.colors.primary, fontSize: 13, fontWeight: '700' },
  version: { color: theme.colors.muted, fontSize: 11, textAlign: 'center', marginTop: 24 },
});
