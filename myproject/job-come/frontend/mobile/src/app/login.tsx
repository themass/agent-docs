import { useState } from 'react';
import { ActivityIndicator, KeyboardAvoidingView, Platform, Pressable, ScrollView, StyleSheet, Text, TextInput, View } from 'react-native';
import { Redirect } from 'expo-router';
import { SafeAreaView } from 'react-native-safe-area-context';
import { ApiError } from '../api/client';
import { useAuth } from '../auth/AuthProvider';
import { theme } from '../theme';

export default function LoginRoute() {
  const { status, login } = useAuth();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  if (status === 'loading') return <SafeAreaView style={styles.safe}><ActivityIndicator color={theme.colors.primary} /></SafeAreaView>;
  if (status === 'signedIn') return <Redirect href="/(tabs)" />;

  async function submit() {
    setError(null); setBusy(true);
    try { await login(email.trim(), password); }
    catch (cause) { setError(cause instanceof ApiError ? cause.message : cause instanceof Error ? cause.message : '登录失败，请稍后重试。'); }
    finally { setBusy(false); }
  }
  return <SafeAreaView style={styles.safe}><KeyboardAvoidingView style={styles.flex} behavior={Platform.OS === 'ios' ? 'padding' : undefined}>
    <ScrollView contentContainerStyle={styles.content} keyboardShouldPersistTaps="handled">
      <View style={styles.brandMark}><Text style={styles.brandGlyph}>J</Text></View>
      <Text style={styles.eyebrow}>JOBCOME · YOUR NEXT CHAPTER</Text>
      <Text style={styles.title}>把下一份工作，{ '\n' }准备得更好。</Text>
      <Text style={styles.subtitle}>登录后继续管理简历、申请进度和面试练习。</Text>
      <View style={styles.form}>
        <Text style={styles.label}>邮箱</Text>
        <TextInput style={styles.input} value={email} onChangeText={setEmail} placeholder="name@example.com" placeholderTextColor="#98A2B3" keyboardType="email-address" autoCapitalize="none" autoCorrect={false} autoComplete="email" accessibilityLabel="邮箱" returnKeyType="next" />
        <Text style={[styles.label, styles.passwordLabel]}>密码</Text>
        <TextInput style={styles.input} value={password} onChangeText={setPassword} placeholder="输入密码" placeholderTextColor="#98A2B3" secureTextEntry autoComplete="current-password" accessibilityLabel="密码" returnKeyType="go" onSubmitEditing={() => void submit()} />
        {error ? <Text accessibilityRole="alert" style={styles.error}>{error}</Text> : null}
        <Pressable accessibilityRole="button" style={({ pressed }) => [styles.button, (pressed || busy) && styles.buttonPressed]} onPress={() => void submit()} disabled={busy || !email.trim() || !password}>
          {busy ? <ActivityIndicator color="#FFFFFF" /> : <Text style={styles.buttonText}>登录 JobCome <Text style={styles.arrow}>→</Text></Text>}
        </Pressable>
        <Text style={styles.privacy}>登录状态安全保存在本机密钥库中。</Text>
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
  form: { gap: 10 }, label: { color: theme.colors.ink, fontSize: 13, fontWeight: '700' }, passwordLabel: { marginTop: 8 },
  input: { height: 54, paddingHorizontal: 16, backgroundColor: theme.colors.surface, borderWidth: 1, borderColor: theme.colors.border, borderRadius: 13, color: theme.colors.ink, fontSize: 16 },
  error: { color: theme.colors.danger, fontSize: 13, lineHeight: 20, marginTop: 2 },
  button: { height: 56, alignItems: 'center', justifyContent: 'center', borderRadius: 14, backgroundColor: theme.colors.primary, marginTop: 11 }, buttonPressed: { opacity: 0.8 },
  buttonText: { color: '#FFFFFF', fontWeight: '700', fontSize: 16 }, arrow: { fontSize: 18 }, privacy: { color: theme.colors.muted, fontSize: 12, textAlign: 'center', marginTop: 9 },
});
