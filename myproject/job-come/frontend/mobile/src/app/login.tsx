import { useState } from 'react';
import { KeyboardAvoidingView, ScrollView, StyleSheet, Text, View } from 'react-native';
import { Redirect } from 'expo-router';
import { SafeAreaView } from 'react-native-safe-area-context';
import { Button, Icon, TextInput } from 'react-native-paper';
import { ApiError } from '../api/client';
import { useAuth } from '../auth/AuthProvider';
import { useI18n } from '../i18n';
import { theme } from '../theme';

export default function LoginRoute() {
  const { status, login } = useAuth();
  const { t } = useI18n();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [revealed, setRevealed] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  if (status === 'loading') return <SafeAreaView style={styles.safe}><View style={styles.flex} /></SafeAreaView>;
  if (status === 'signedIn') return <Redirect href="/(tabs)" />;

  async function submit() {
    setError(null); setBusy(true);
    try { await login(email.trim(), password); }
    catch (cause) { setError(cause instanceof ApiError ? cause.message : cause instanceof Error ? cause.message : t('login.failureFallback')); }
    finally { setBusy(false); }
  }
  return <SafeAreaView style={styles.safe}><KeyboardAvoidingView style={styles.flex} behavior="padding">
    <ScrollView contentContainerStyle={styles.content} keyboardShouldPersistTaps="handled">
      <View style={styles.brandMark}><Text style={styles.brandGlyph}>J</Text></View>
      <Text style={styles.eyebrow}>{t('login.eyebrow')}</Text>
      <Text style={styles.title}>{t('login.title')}</Text>
      <Text style={styles.subtitle}>{t('login.subtitle')}</Text>
      <View style={styles.form}>
        <TextInput
          label={t('login.emailLabel')} mode="outlined" value={email} onChangeText={setEmail}
          placeholder={t('login.emailPlaceholder')} keyboardType="email-address" autoCapitalize="none" autoCorrect={false}
          autoComplete="email" accessibilityLabel={t('login.emailA11y')} returnKeyType="next"
          left={<TextInput.Icon icon="email-outline" />}
        />
        <TextInput
          label={t('login.passwordLabel')} mode="outlined" value={password} onChangeText={setPassword}
          placeholder={t('login.passwordPlaceholder')} secureTextEntry={!revealed} autoComplete="current-password"
          accessibilityLabel={t('login.passwordA11y')} returnKeyType="go" onSubmitEditing={() => void submit()}
          right={<TextInput.Icon icon={() => <Icon source={revealed ? 'eye-off-outline' : 'eye-outline'} size={22} color={theme.colors.muted} />} accessibilityLabel={revealed ? t('login.hidePassword') : t('login.showPassword')} onPress={() => setRevealed((v) => !v)} />}
        />
        {error ? <Text accessibilityRole="alert" style={styles.error}>{error}</Text> : null}
        <Button mode="contained" loading={busy} disabled={!email.trim() || !password} onPress={() => void submit()} style={styles.button} contentStyle={styles.buttonContent}>
          {t('login.submit')}
        </Button>
        <Text style={styles.privacy}>{t('login.privacy')}</Text>
      </View>
    </ScrollView>
  </KeyboardAvoidingView></SafeAreaView>;
}

const styles = StyleSheet.create({
  safe: { flex: 1, backgroundColor: theme.colors.background }, flex: { flex: 1 },
  content: { flexGrow: 1, justifyContent: 'center', paddingHorizontal: 26, paddingVertical: 36 },
  brandMark: { width: 46, height: 46, borderRadius: 15, backgroundColor: theme.colors.primary, alignItems: 'center', justifyContent: 'center', marginBottom: 30, shadowColor: theme.colors.primary, shadowOpacity: 0.2, shadowRadius: 12, shadowOffset: { width: 0, height: 6 }, elevation: 4 },
  brandGlyph: { color: '#FFFFFF', fontSize: 25, fontWeight: '800' }, eyebrow: { color: theme.colors.primary, fontSize: 11, fontWeight: '800', letterSpacing: 1.8, marginBottom: 14 },
  title: { color: theme.colors.ink, fontSize: 32, lineHeight: 42, fontWeight: '700', letterSpacing: -0.5 }, subtitle: { color: theme.colors.muted, fontSize: 15, lineHeight: 23, marginTop: 12, marginBottom: 31 },
  form: { gap: 12 },
  error: { color: theme.colors.danger, fontSize: 13, lineHeight: 20 },
  button: { marginTop: 6 }, buttonContent: { height: 52 },
  privacy: { color: theme.colors.muted, fontSize: 12, textAlign: 'center', marginTop: 4 },
});
