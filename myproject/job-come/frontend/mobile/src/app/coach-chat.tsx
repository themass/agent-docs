import { useCallback, useEffect, useRef, useState } from 'react';
import { ActivityIndicator, KeyboardAvoidingView, FlatList, Pressable, StyleSheet, Text, TextInput, View } from 'react-native';
import { Stack, router, useLocalSearchParams } from 'expo-router';
import { Ionicons } from '@expo/vector-icons';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import * as Haptics from 'expo-haptics';
import {
  cancelAgentRun, confirmAgentPatch, createAgentSession, listAgentMessages, streamAgentMessage,
  type AgentSession, type AgentStreamEvent,
} from '../api/agentApi';
import { getMockProgress, type MockProgress } from '../api/interviewApi';
import { useAuth } from '../auth/AuthProvider';
import { useI18n, translate, type Translate } from '../i18n';
import type { MessageKey } from '../i18n/types';
import { theme } from '../theme';

type Role = 'user' | 'assistant' | 'system';
type Bubble = { id: string; role: Role; content: string; pending?: boolean; failed?: boolean; status?: string };

/** Roles the app can open, matching the entry roles in backend/agent/roles.yaml. */
const ROLES = [
  { key: 'coach-mock', labelKey: 'coach.roleCoachMock', placeholderKey: 'coach.roleCoachMockPlaceholder' },
  { key: 'resume-coach', labelKey: 'coach.roleResumeCoach', placeholderKey: 'coach.roleResumeCoachPlaceholder' },
] as const satisfies readonly { key: string; labelKey: MessageKey; placeholderKey: MessageKey }[];

/** Same opener the web flywheel sends when a round starts (coach-agent/page.tsx).
 * This is request payload the interviewer expects in Chinese, not UI copy. */
const MOCK_OPENER = '你好，我准备好了，可以开始面试了。';
/** Safety net only; the chat also asks right after every interviewer turn, which is when progress moves. */
const PROGRESS_POLL_MS = 15_000;
const STAGE_KEYS: Record<string, MessageKey> = {
  opening: 'coach.stage.opening', experience: 'coach.stage.experience', core: 'coach.stage.core',
  scenario: 'coach.stage.scenario', candidate_qa: 'coach.stage.candidate_qa',
};

export default function CoachChatRoute() {
  const { roleId, sessionId: presetId, intent, mockSessionId } = useLocalSearchParams<{ roleId?: string; sessionId?: string; intent?: string; mockSessionId?: string }>();
  const { activeProfileId } = useAuth();
  const { t } = useI18n();
  // Latest translator for the send callback: a ref keeps `send` from depending on the locale
  // (which would break the manual memoization the compiler checks) while still using the
  // language selected at send time.
  const translateRef = useRef<Translate>(t);
  useEffect(() => { translateRef.current = t; }, [t]);
  const insets = useSafeAreaInsets();
  const role = ROLES.some((r) => r.key === roleId) ? (roleId as string) : 'coach-mock';
  const roleEntry = ROLES.find((r) => r.key === role);

  const [session, setSession] = useState<AgentSession | null>(null);
  const sessionRef = useRef<AgentSession | null>(null);
  const bootKeyRef = useRef<string | null>(null);
  const [bootAttempt, setBootAttempt] = useState(0);
  const [bubbles, setBubbles] = useState<Bubble[]>([]);
  const [draft, setDraft] = useState('');
  const [sending, setSending] = useState(false);
  const [statusText, setStatusText] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [ready, setReady] = useState(false);
  const [pendingConfirm, setPendingConfirm] = useState<{ id: string; entries: PatchEntry[] } | null>(null);
  // The mock round this chat is bound to. interview.tsx creates the session and passes its id;
  // the first message carries it in ui_context so the server binds the interviewer to it.
  const [mockId, setMockId] = useState<string | null>(mockSessionId ?? null);
  const [progress, setProgress] = useState<MockProgress | null>(null);
  const [endedMockId, setEndedMockId] = useState<string | null>(null);
  const autoOpened = useRef(false);
  const abort = useRef<AbortController | null>(null);
  const listRef = useRef<FlatList<Bubble>>(null);

  useEffect(() => {
    let mounted = true;
    const boot = async () => {
      try {
        // A retry must reuse a session that was already created before the history read failed,
        // or it would start a second conversation for the same screen. A different role/round
        // is a different conversation, so its previous session is not reused.
        const bootKey = `${role}|${presetId ?? ''}|${activeProfileId ?? ''}`;
        const existing = bootKeyRef.current === bootKey ? sessionRef.current : null;
        bootKeyRef.current = bootKey;
        const created = existing ? null : presetId ? null : await createAgentSession({ profile_id: activeProfileId, role_id: role });
        if (!mounted) return;
        const active = existing ?? created ?? { id: presetId as string, deerflow_thread_id: '', role_id: role, status: 'active', profile_id: activeProfileId, created_at: '' };
        sessionRef.current = active;
        setSession(active);
        const history = await listAgentMessages(active.id);
        if (!mounted) return;
        setBubbles(history.messages
          .filter((m) => (m.event_type === 'user_message' || m.event_type === 'assistant_message') && m.content)
          .map((m) => ({ id: m.id, role: m.event_type === 'user_message' ? 'user' as Role : 'assistant' as Role, content: m.content as string })));
      } catch (cause) {
        if (mounted) setError(cause instanceof Error ? cause.message : translate('coach.startError'));
      } finally { if (mounted) setReady(true); }
    };
    void boot();
    return () => { mounted = false; abort.current?.abort(); };
  }, [role, presetId, activeProfileId, bootAttempt]);

  const scrollToEnd = useCallback(() => listRef.current?.scrollToEnd({ animated: true }), []);

  const refreshProgress = useCallback(async () => {
    if (!mockId) return;
    try {
      const next = await getMockProgress(mockId);
      setProgress(next);
      // Whoever ended the round (the candidate, the interviewer's jc_mock_end, or the idle timeout),
      // the server is the one who knows. Leave the round and point at the report on the way.
      if (next.status !== 'active') { setMockId(null); setEndedMockId(mockId); }
    } catch { /* a failed poll keeps the last known state; the interval retries */ }
  }, [mockId]);

  useEffect(() => {
    if (!mockId) return;
    const timer = setTimeout(() => { void refreshProgress(); }, 0);
    const interval = setInterval(() => { void refreshProgress(); }, PROGRESS_POLL_MS);
    return () => { clearTimeout(timer); clearInterval(interval); };
  }, [mockId, refreshProgress]);

  // Not wrapped in useCallback: the send path reads the latest locale through translateRef, and
  // an inline function keeps it out of the compiler's manual-memoization analysis.
  async function send(text: string) {
    const content = text.trim();
    if (!content || !session || sending) return;
    setError(null); setDraft(''); setSending(true);
    const clientId = `app_${Date.now()}_${Math.random().toString(36).slice(2, 8)}`;
    setBubbles((current) => [...current, { id: clientId, role: 'user', content }, { id: `${clientId}_a`, role: 'assistant', content: '', pending: true }]);
    scrollToEnd();

    const controller = new AbortController();
    abort.current = controller;
    let answer = '';
    let failure: string | null = null;
    try {
      await streamAgentMessage(session.id, {
        content,
        client_message_id: clientId,
        // Mirrors the web coach-agent page: a live mock round travels in ui_context so the
        // interviewer tools act on it. Without a round the chat is a plain coach conversation,
        // and the server uses `page`/`step` to know what "this one" means - a resume-coach
        // conversation started from the resume tab is the resume workbench at review time.
        ui_context: {
          page: mockId ? 'coach-agent' : role === 'resume-coach' ? 'resume-agent' : 'coach-chat',
          step: mockId ? 'mock' : 'review',
          focus: null,
          mock_session_id: mockId,
          intent: intent === 'archive' ? 'archive' : null,
        },
      }, (event: AgentStreamEvent) => {
        switch (event.type) {
          case 'token': {
            answer += event.content ?? '';
            setBubbles((current) => current.map((b) => (b.id === `${clientId}_a` ? { ...b, content: answer, pending: false } : b)));
            break;
          }
          case 'queued': setStatusText(event.ahead ? translateRef.current('coach.queuedAhead', { ahead: event.ahead }) : translateRef.current('coach.queued')); break;
          case 'skill': setStatusText(event.name ? translateRef.current('coach.usingSkill', { name: event.name }) : null); break;
          case 'tool_start': setStatusText(translateRef.current('coach.processing', { name: event.name ?? translateRef.current('coach.toolFallback') })); break;
          case 'thinking': setStatusText(translateRef.current('coach.thinking')); break;
          case 'confirm':
            if (event.confirm_id) setPendingConfirm({ id: event.confirm_id, entries: summarizePatch(event.patch, translateRef.current) });
            setStatusText(null);
            break;
          case 'error': failure = event.message || translateRef.current('coach.turnFailed'); break;
          case 'done': setStatusText(null); break;
          default: break;
        }
      }, { signal: controller.signal });
    } catch (cause) {
      if (!controller.signal.aborted) failure = cause instanceof Error ? cause.message : translateRef.current('coach.sendFailed');
    }

    setBubbles((current) => current.map((b) => (b.id === `${clientId}_a`
      ? { ...b, content: answer, pending: false, failed: Boolean(failure) }
      : b)));
    if (failure) { setError(failure); await Haptics.notificationAsync(Haptics.NotificationFeedbackType.Error); }
    else await Haptics.notificationAsync(Haptics.NotificationFeedbackType.Success);
    setStatusText(null); setSending(false);
    // Progress moves exactly when the interviewer finishes a turn; ask right then instead of
    // waiting for the interval, the same order the web page keeps.
    if (!failure && mockId) void refreshProgress();
  }

  // The auto-open effect must not re-run on every render just because `send` is inline; a ref
  // holds the current send and the effect below only reacts to round state.
  const sendRef = useRef(send);
  useEffect(() => { sendRef.current = send; });

  // A mock round started from the interview tab opens itself: the web flywheel sends the same
  // opener so the interviewer takes the first turn without the candidate typing a greeting.
  useEffect(() => {
    if (!ready || !session || !mockId || autoOpened.current || bubbles.length) return;
    autoOpened.current = true;
    void sendRef.current(MOCK_OPENER);
  }, [ready, session, mockId, bubbles.length]);

  async function stop() {
    abort.current?.abort();
    if (session) await cancelAgentRun(session.id).catch(() => {});
    setSending(false); setStatusText(null);
  }

  async function decide(approved: boolean) {
    if (!session || !pendingConfirm) return;
    try {
      await confirmAgentPatch(session.id, pendingConfirm.id, approved);
      setBubbles((current) => [...current, {
        id: `${pendingConfirm.id}_outcome`, role: 'system',
        content: approved ? t('coach.patchAccepted', { labels: pendingConfirm.entries.map((e) => e.label).join(t('coach.labelListSeparator')) }) : t('coach.patchRejected'),
      }]);
      await Haptics.notificationAsync(approved ? Haptics.NotificationFeedbackType.Success : Haptics.NotificationFeedbackType.Warning);
    } catch (cause) { setError(cause instanceof Error ? cause.message : t('coach.confirmFailed')); }
    setPendingConfirm(null);
    scrollToEnd();
  }

  const placeholder = roleEntry ? t(roleEntry.placeholderKey) : t('coach.fallbackPlaceholder');

  return <>
    <Stack.Screen options={{ headerShown: true, title: roleEntry ? t(roleEntry.labelKey) : t('coach.fallbackRole'), headerBackTitle: t('common.back') }} />
    <KeyboardAvoidingView style={styles.flex} behavior="padding">
      {!ready ? <View style={styles.center}><ActivityIndicator color={theme.colors.primary} /><Text style={styles.muted}>{t('coach.starting')}</Text></View> : <>
        {mockId && progress ? <MockProgressBar progress={progress} /> : null}
        <FlatList
          ref={listRef}
          data={bubbles}
          keyExtractor={(item) => item.id}
          contentContainerStyle={styles.listContent}
          onContentSizeChange={scrollToEnd}
          ListEmptyComponent={<View style={styles.empty}>
            <Ionicons name={role === 'coach-mock' ? 'mic-outline' : 'document-text-outline'} size={30} color={theme.colors.primary} />
            <Text style={styles.emptyTitle}>{role === 'coach-mock' ? t('coach.emptyMockTitle') : t('coach.emptyResumeTitle')}</Text>
            <Text style={styles.emptyBody}>{role === 'coach-mock' ? t('coach.emptyMockBody') : t('coach.emptyResumeBody')}</Text>
          </View>}
          renderItem={({ item }) => <BubbleView bubble={item} />}
        />
        {error ? <View accessibilityRole="alert" style={styles.notice}><Text style={styles.noticeText}>{error}</Text>{!session ? <Pressable accessibilityRole="button" onPress={() => { setError(null); setReady(false); setBootAttempt((value) => value + 1); }} style={styles.noticeRetry}><Text style={styles.noticeRetryText}>{t('common.retry')}</Text></Pressable> : null}</View> : null}
        {endedMockId ? <View style={styles.endedRow}>
          <Text style={styles.endedText}>{t('coach.mockEnded')}</Text>
          <Pressable accessibilityRole="button" onPress={() => router.push({ pathname: '/report/[sessionId]', params: { sessionId: endedMockId } })} style={styles.endedLink}><Text style={styles.endedLinkText}>{t('coach.viewReport')}</Text></Pressable>
        </View> : null}
        {pendingConfirm ? <ConfirmCard entries={pendingConfirm.entries} onDecide={(ok) => void decide(ok)} /> : null}
        {statusText ? <View style={styles.statusRow}><ActivityIndicator size="small" color={theme.colors.primary} /><Text style={styles.statusText}>{statusText}</Text></View> : null}
        <View style={[styles.composer, { paddingBottom: Math.max(insets.bottom, 12) }]}>
          <TextInput
            style={styles.input} value={draft} onChangeText={setDraft} placeholder={placeholder} placeholderTextColor="#98A2B3"
            multiline submitBehavior="newline" editable={!sending}
          />
          {sending
            ? <Pressable accessibilityRole="button" onPress={() => void stop()} style={[styles.sendBtn, styles.stopBtn]}><Text style={styles.sendText}>{t('coach.stop')}</Text></Pressable>
            : <Pressable accessibilityRole="button" disabled={!draft.trim()} onPress={() => void send(draft)} style={[styles.sendBtn, !draft.trim() && styles.dim]}><Ionicons name="arrow-up" size={20} color="#FFFFFF" /></Pressable>}
        </View>
      </>}
    </KeyboardAvoidingView>
  </>;
}

/** A proposed patch is dotted payload paths to new values. Show the leaf label AND the value the
 * coach wants to write, not just the field name — approving blind is not consent. */
type PatchEntry = { label: string; value: string };

function fieldLabel(key: string, t: Translate): string {
  const messageKey = FIELD_KEYS[key];
  return messageKey ? t(messageKey) : key;
}

function summarizePatch(patch: Record<string, unknown> | undefined, t: Translate): PatchEntry[] {
  if (!patch) return [];
  return Object.entries(patch).map(([path, value]) => {
    const leaf = path.split('.').pop() ?? path;
    return { label: fieldLabel(leaf, t), value: describePatchValue(value, t) };
  });
}

function describePatchValue(value: unknown, t: Translate): string {
  if (typeof value === 'string') return value;
  if (Array.isArray(value)) return value.map((item) => describePatchValue(item, t)).join(t('coach.listSeparator'));
  if (value === null || value === undefined) return t('coach.clearValue');
  if (typeof value === 'object') {
    const entries = Object.entries(value as Record<string, unknown>);
    return entries.map(([k, v]) => `${fieldLabel(k, t)}${t('coach.mapSeparator')}${describePatchValue(v, t)}`).join(t('coach.listSeparator'));
  }
  return String(value);
}

const FIELD_KEYS: Record<string, MessageKey> = {
  name: 'coach.field.name', email: 'coach.field.email', phone: 'coach.field.phone', location: 'coach.field.location', summary: 'coach.field.summary',
  highlights: 'coach.field.highlights', scope: 'coach.field.scope', company: 'coach.field.company', title: 'coach.field.title', skills: 'coach.field.skills',
};

function MockProgressBar({ progress }: { progress: MockProgress }) {
  const { t } = useI18n();
  const stageKey = STAGE_KEYS[progress.stage];
  const stage = stageKey ? t(stageKey) : progress.stage;
  const ratio = progress.main_limit ? Math.min(progress.asked_main / progress.main_limit, 1) : 0;
  return <View style={styles.mockBar}>
    <View style={styles.mockBarTop}>
      <Text style={styles.mockBarStage}>{t('coach.progressStage', { stage })}</Text>
      <Text style={styles.mockBarCount}>{t('coach.progressCount', { asked: progress.asked_main, limit: progress.main_limit ?? 0 })}{progress.remaining_main ? t('coach.progressRemaining', { count: progress.remaining_main }) : ''}</Text>
    </View>
    <View style={styles.mockTrack}><View style={[styles.mockFill, { width: `${ratio * 100}%` }]} /></View>
  </View>;
}

function ConfirmCard({ entries, onDecide }: { entries: PatchEntry[]; onDecide: (approved: boolean) => void }) {
  const { t } = useI18n();
  return <View style={styles.confirmCard}>
    <Text style={styles.confirmTitle}>{t('coach.confirmTitle')}</Text>
    {entries.length ? entries.map((entry, i) => <View key={`${entry.label}_${i}`} style={styles.confirmEntry}>
      <Text style={styles.confirmLabel}>{entry.label}</Text>
      <Text style={styles.confirmValue}>{entry.value}</Text>
    </View>) : <Text style={styles.confirmBody}>{t('coach.confirmEmpty')}</Text>}
    <View style={styles.confirmRow}>
      <Pressable accessibilityRole="button" onPress={() => onDecide(false)} style={styles.confirmReject}><Text style={styles.confirmRejectText}>{t('coach.reject')}</Text></Pressable>
      <Pressable accessibilityRole="button" onPress={() => onDecide(true)} style={styles.confirmAccept}><Text style={styles.confirmAcceptText}>{t('coach.accept')}</Text></Pressable>
    </View>
  </View>;
}

function BubbleView({ bubble }: { bubble: Bubble }) {
  const { t } = useI18n();
  if (bubble.role === 'system') {
    return <View style={styles.systemRow}><Text style={styles.systemText}>{bubble.content}</Text></View>;
  }
  if (bubble.role === 'assistant') {
    return <View style={[styles.row, styles.rowLeft]}>
      <View style={[styles.bubble, styles.bubbleAssistant]}>
        {bubble.content ? <Text style={styles.text}>{bubble.content}</Text>
          : <View style={styles.typingRow}><ActivityIndicator size="small" color={theme.colors.primary} /><Text style={styles.muted}>{bubble.pending ? t('coach.typing') : t('coach.noOutput')}</Text></View>}
        {bubble.failed ? <Text style={styles.bubbleError}>{t('coach.incomplete')}</Text> : null}
      </View>
    </View>;
  }
  return <View style={[styles.row, styles.rowRight]}><View style={[styles.bubble, styles.bubbleUser]}><Text style={[styles.text, styles.textUser]}>{bubble.content}</Text></View></View>;
}

const styles = StyleSheet.create({
  flex: { flex: 1, backgroundColor: theme.colors.background },
  center: { flex: 1, alignItems: 'center', justifyContent: 'center', gap: 10 },
  listContent: { padding: 16, paddingBottom: 24, gap: 10 },
  row: { flexDirection: 'row' }, rowLeft: { justifyContent: 'flex-start' }, rowRight: { justifyContent: 'flex-end' },
  bubble: { maxWidth: '86%', borderRadius: 16, paddingHorizontal: 13, paddingVertical: 10 },
  bubbleUser: { backgroundColor: theme.colors.primary, borderBottomRightRadius: 5 },
  bubbleAssistant: { backgroundColor: theme.colors.surface, borderWidth: 1, borderColor: theme.colors.border, borderBottomLeftRadius: 5 },
  text: { color: theme.colors.ink, fontSize: 14, lineHeight: 21 },
  textUser: { color: '#FFFFFF' },
  typingRow: { flexDirection: 'row', alignItems: 'center', gap: 8 },
  bubbleError: { color: theme.colors.danger, fontSize: 11, marginTop: 6 },
  empty: { alignItems: 'center', gap: 10, paddingVertical: 60, paddingHorizontal: 30 },
  emptyTitle: { color: theme.colors.ink, fontSize: 17, fontWeight: '700' },
  emptyBody: { color: theme.colors.muted, fontSize: 13, lineHeight: 20, textAlign: 'center' },
  notice: { marginHorizontal: 16, marginBottom: 8, backgroundColor: '#FEF3F2', borderRadius: 12, padding: 11 },
  noticeText: { color: theme.colors.danger, fontSize: 12, lineHeight: 18 },
  noticeRetry: { alignSelf: 'flex-start', marginTop: 7, paddingVertical: 2 },
  noticeRetryText: { color: theme.colors.danger, fontSize: 12, fontWeight: '700' },
  statusRow: { flexDirection: 'row', alignItems: 'center', gap: 8, paddingHorizontal: 18, paddingVertical: 7 },
  statusText: { color: theme.colors.muted, fontSize: 12 },
  composer: { flexDirection: 'row', alignItems: 'flex-end', gap: 9, paddingHorizontal: 14, paddingTop: 10, borderTopWidth: 1, borderTopColor: theme.colors.border, backgroundColor: theme.colors.surface },
  input: { flex: 1, minHeight: 42, maxHeight: 120, borderWidth: 1, borderColor: theme.colors.border, borderRadius: 14, paddingHorizontal: 12, paddingVertical: 10, color: theme.colors.ink, fontSize: 14, lineHeight: 20, backgroundColor: theme.colors.background },
  sendBtn: { width: 44, height: 44, borderRadius: 15, alignItems: 'center', justifyContent: 'center', backgroundColor: theme.colors.primary },
  stopBtn: { backgroundColor: theme.colors.danger, width: 56 }, sendText: { color: '#FFFFFF', fontSize: 12, fontWeight: '700' }, dim: { opacity: 0.45 },
  muted: { color: theme.colors.muted, fontSize: 12 },
  systemRow: { alignItems: 'center', paddingVertical: 4 },
  systemText: { color: theme.colors.muted, fontSize: 11 },
  mockBar: { paddingHorizontal: 16, paddingTop: 10, gap: 7 },
  mockBarTop: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' },
  mockBarStage: { color: theme.colors.ink, fontSize: 11, fontWeight: '700' },
  mockBarCount: { color: theme.colors.muted, fontSize: 11 },
  mockTrack: { height: 4, backgroundColor: theme.colors.primarySoft, borderRadius: 3, overflow: 'hidden' },
  mockFill: { height: 4, backgroundColor: theme.colors.primary },
  endedRow: { marginHorizontal: 16, marginBottom: 8, backgroundColor: '#EEFBF3', borderRadius: 12, padding: 11, gap: 6 },
  endedText: { color: theme.colors.ink, fontSize: 12, lineHeight: 18 },
  endedLink: { alignSelf: 'flex-start' },
  endedLinkText: { color: theme.colors.primary, fontSize: 12, fontWeight: '700' },
  confirmEntry: { marginTop: 6 },
  confirmLabel: { color: theme.colors.ink, fontSize: 11, fontWeight: '700' },
  confirmValue: { color: theme.colors.muted, fontSize: 12, lineHeight: 18, marginTop: 2 },
  confirmCard: { marginHorizontal: 16, marginBottom: 8, backgroundColor: theme.colors.primarySoft, borderRadius: 14, padding: 13 },
  confirmTitle: { color: theme.colors.ink, fontSize: 13, fontWeight: '700', marginBottom: 6 },
  confirmBody: { color: theme.colors.muted, fontSize: 12, lineHeight: 18 },
  confirmRow: { flexDirection: 'row', gap: 9, marginTop: 11 },
  confirmAccept: { flex: 1, minHeight: 40, alignItems: 'center', justifyContent: 'center', backgroundColor: theme.colors.primary, borderRadius: 11 },
  confirmAcceptText: { color: '#FFFFFF', fontSize: 13, fontWeight: '700' },
  confirmReject: { flex: 1, minHeight: 40, alignItems: 'center', justifyContent: 'center', borderWidth: 1, borderColor: theme.colors.border, backgroundColor: theme.colors.surface, borderRadius: 11 },
  confirmRejectText: { color: theme.colors.muted, fontSize: 13, fontWeight: '700' },
});
