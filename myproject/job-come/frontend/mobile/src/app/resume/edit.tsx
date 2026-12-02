import { useCallback, useEffect, useState } from 'react';
import { ActivityIndicator, KeyboardAvoidingView, Pressable, ScrollView, StyleSheet, Text, TextInput, View } from 'react-native';
import { Stack, router, useLocalSearchParams } from 'expo-router';
import { Ionicons } from '@expo/vector-icons';
import { getProfile, updateProfileContact, type Profile } from '../../api/profileApi';
import { useAuth } from '../../auth/AuthProvider';
import { theme } from '../../theme';

export default function ResumeEditRoute() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const { activeProfileId } = useAuth();
  const profileId = id ?? activeProfileId ?? '';

  const [profile, setProfile] = useState<Profile | null>(null);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [form, setForm] = useState({ name: '', email: '', phone: '', location: '', summary: '' });
  const [busy, setBusy] = useState(false);
  const [saveError, setSaveError] = useState<string | null>(null);

  const load = useCallback(async () => {
    if (!profileId) return;
    try {
      const detail = await getProfile(profileId);
      // Every state change lands after an await: an effect that sets state synchronously
      // cascades renders, and this rule is what keeps the first frame from flashing.
      setLoadError(null);
      setProfile(detail);
      setForm({
        name: detail.payload.contact.name ?? '', email: detail.payload.contact.email ?? '',
        phone: detail.payload.contact.phone ?? '', location: detail.payload.contact.location ?? '',
        summary: detail.payload.summary ?? '',
      });
    } catch (cause) { setLoadError(cause instanceof Error ? cause.message : '暂时无法读取档案。'); }
    finally { setLoading(false); }
  }, [profileId]);

  // Deferred to a timer, not called inline: the rule this repo already uses for fetch-on-mount
  // screens. An inline call has the effect set state before React has painted the first frame.
  useEffect(() => {
    const timer = setTimeout(() => { void load(); }, 0);
    return () => clearTimeout(timer);
  }, [load]);

  const dirty = profile ? (
    form.name !== (profile.payload.contact.name ?? '') || form.email !== (profile.payload.contact.email ?? '')
    || form.phone !== (profile.payload.contact.phone ?? '') || form.location !== (profile.payload.contact.location ?? '')
    || form.summary !== (profile.payload.summary ?? '')
  ) : false;

  async function save() {
    if (!profile || !dirty) return;
    setSaveError(null); setBusy(true);
    try {
      await updateProfileContact(profileId, profile, { name: form.name.trim(), email: form.email.trim(), phone: form.phone.trim(), location: form.location.trim() }, form.summary);
      router.back();
    } catch (cause) { setSaveError(cause instanceof Error ? cause.message : '保存失败，请重试。'); }
    finally { setBusy(false); }
  }

  return <>
    <Stack.Screen options={{ headerShown: true, title: '修改档案', headerBackTitle: '返回' }} />
    <KeyboardAvoidingView style={styles.flex} behavior="padding">
      <ScrollView contentContainerStyle={styles.content} keyboardShouldPersistTaps="handled">
        {loading ? <View style={styles.loading}><ActivityIndicator color={theme.colors.primary} /><Text style={styles.muted}>正在读取档案…</Text></View> : null}
        {!loading && loadError ? <View style={styles.notice}><Text style={styles.noticeText}>{loadError}</Text><Pressable accessibilityRole="button" onPress={() => { setLoading(true); void load(); }} style={styles.linkButton}><Text style={styles.linkText}>重试</Text></Pressable></View> : null}
        {profile ? <>
          <Text style={styles.hint}>改动保存后立即生效，导出简历时使用最新内容。</Text>
          <Field label="姓名" value={form.name} onChangeText={(v) => setForm((f) => ({ ...f, name: v }))} maxLength={128} />
          <Field label="邮箱" value={form.email} onChangeText={(v) => setForm((f) => ({ ...f, email: v }))} keyboardType="email-address" autoCapitalize="none" maxLength={254} />
          <Field label="电话" value={form.phone} onChangeText={(v) => setForm((f) => ({ ...f, phone: v }))} keyboardType="phone-pad" maxLength={64} />
          <Field label="所在地" value={form.location} onChangeText={(v) => setForm((f) => ({ ...f, location: v }))} maxLength={128} />
          <Text style={styles.label}>个人概述</Text>
          <TextInput style={[styles.input, styles.textArea]} multiline value={form.summary} onChangeText={(v) => setForm((f) => ({ ...f, summary: v }))} placeholder="一段话说明你的方向和最重要的成果" placeholderTextColor="#98A2B3" textAlignVertical="top" />
          {saveError ? <View style={styles.notice}><Text style={styles.noticeText}>{saveError}</Text></View> : null}
          <Pressable accessibilityRole="button" disabled={!dirty || busy} onPress={() => void save()} style={[styles.primary, (!dirty || busy) && styles.dim]}>
            {busy ? <ActivityIndicator color="#FFFFFF" /> : <Text style={styles.primaryText}>保存修改</Text>}
          </Pressable>
          <View style={styles.tipRow}><Ionicons name="sparkles-outline" size={16} color={theme.colors.muted} /><Text style={styles.tip}>想让描述更有力？用「优化简历」生成拔高稿，或在求职教练对话里让 AI 帮你改。</Text></View>
        </> : null}
      </ScrollView>
    </KeyboardAvoidingView>
  </>;
}

function Field({ label, value, onChangeText, ...rest }: { label: string; value: string; onChangeText: (v: string) => void } & React.ComponentProps<typeof TextInput>) {
  return <>
    <Text style={styles.label}>{label}</Text>
    <TextInput style={styles.input} value={value} onChangeText={onChangeText} {...rest} />
  </>;
}

const styles = StyleSheet.create({
  flex: { flex: 1, backgroundColor: theme.colors.background },
  content: { padding: 20, paddingBottom: 40 },
  loading: { alignItems: 'center', gap: 10, paddingVertical: 50 },
  hint: { color: theme.colors.muted, fontSize: 13, lineHeight: 20, marginBottom: 4 },
  label: { color: theme.colors.ink, fontSize: 12, fontWeight: '700', marginTop: 14, marginBottom: 6 },
  input: { minHeight: 46, borderWidth: 1, borderColor: theme.colors.border, borderRadius: 12, paddingHorizontal: 12, color: theme.colors.ink, fontSize: 14, backgroundColor: theme.colors.surface },
  textArea: { minHeight: 130, padding: 12, lineHeight: 21 },
  primary: { minHeight: 50, alignItems: 'center', justifyContent: 'center', backgroundColor: theme.colors.primary, borderRadius: 13, marginTop: 22 },
  primaryText: { color: '#FFFFFF', fontSize: 14, fontWeight: '700' }, dim: { opacity: 0.55 },
  notice: { backgroundColor: '#FEF3F2', borderRadius: 12, padding: 12, marginTop: 14, gap: 8 },
  noticeText: { color: theme.colors.danger, fontSize: 12, lineHeight: 18 },
  linkButton: { alignSelf: 'flex-start' }, linkText: { color: theme.colors.danger, fontSize: 12, fontWeight: '700' },
  tipRow: { flexDirection: 'row', gap: 8, alignItems: 'flex-start', marginTop: 18 },
  tip: { flex: 1, color: theme.colors.muted, fontSize: 12, lineHeight: 18 },
  muted: { color: theme.colors.muted, fontSize: 12 },
});
