import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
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
import { theme } from '../theme';

type Role = 'user' | 'assistant' | 'system';
type Bubble = { id: string; role: Role; content: string; pending?: boolean; failed?: boolean; status?: string };

/** Roles the app can open, matching the entry roles in backend/agent/roles.yaml. */
const ROLES = [
  { key: 'coach-mock', label: '面试教练', placeholder: '回答面试官的问题，或说「下一题」…' },
  { key: 'resume-coach', label: '简历教练', placeholder: '说说你的经历，让教练帮你整理…' },
];

/** Same opener the web flywheel sends when a round starts (coach-agent/page.tsx). */
const MOCK_OPENER = '你好，我准备好了，可以开始面试了。';
/** Safety net only; the chat also asks right after every interviewer turn, which is when progress moves. */
const PROGRESS_POLL_MS = 15_000;
const STAGE_LABELS: Record<string, string> = {
  opening: '开场', experience: '经历', core: '核心', scenario: '情景', candidate_qa: '自由提问',
};

export default function CoachChatRoute() {
  const { roleId, sessionId: presetId, intent, mockSessionId } = useLocalSearchParams<{ roleId?: string; sessionId?: string; intent?: string; mockSessionId?: string }>();
  const { activeProfileId } = useAuth();
  const insets = useSafeAreaInsets();
  const role = ROLES.some((r) => r.key === roleId) ? (roleId as string) : 'coach-mock';

  const [session, setSession] = useState<AgentSession | null>(null);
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
        const created = presetId ? null : await createAgentSession({ profile_id: activeProfileId, role_id: role });
        if (!mounted) return;
        const active = created ?? { id: presetId as string, deerflow_thread_id: '', role_id: role, status: 'active', profile_id: activeProfileId, created_at: '' };
        setSession(active);
        const history = await listAgentMessages(active.id);
        if (!mounted) return;
        setBubbles(history.messages
          .filter((m) => (m.event_type === 'user_message' || m.event_type === 'assistant_message') && m.content)
          .map((m) => ({ id: m.id, role: m.event_type === 'user_message' ? 'user' as Role : 'assistant' as Role, content: m.content as string })));
      } catch (cause) {
        if (mounted) setError(cause instanceof Error ? cause.message : '无法开始对话。');
      } finally { if (mounted) setReady(true); }
    };
    void boot();
    return () => { mounted = false; abort.current?.abort(); };
  }, [role, presetId, activeProfileId]);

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

  const send = useCallback(async (text: string) => {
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
          case 'queued': setStatusText(`排队中${event.ahead ? `，前面还有 ${event.ahead} 个` : ''}`); break;
          case 'skill': setStatusText(event.name ? `使用「${event.name}」` : null); break;
          case 'tool_start': setStatusText(`正在处理：${event.name ?? '工具'}`); break;
          case 'thinking': setStatusText('思考中…'); break;
          case 'confirm':
            if (event.confirm_id) setPendingConfirm({ id: event.confirm_id, entries: summarizePatch(event.patch) });
            setStatusText(null);
            break;
          case 'error': failure = event.message || '本轮回答失败。'; break;
          case 'done': setStatusText(null); break;
          default: break;
        }
      }, { signal: controller.signal });
    } catch (cause) {
      if (!controller.signal.aborted) failure = cause instanceof Error ? cause.message : '发送失败，请重试。';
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
  }, [session, sending, scrollToEnd, mockId, intent, role, refreshProgress]);

  // A mock round started from the interview tab opens itself: the web flywheel sends the same
  // opener so the interviewer takes the first turn without the candidate typing a greeting.
  useEffect(() => {
    if (!ready || !session || !mockId || autoOpened.current || bubbles.length) return;
    autoOpened.current = true;
    void send(MOCK_OPENER);
  }, [ready, session, mockId, bubbles.length, send]);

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
        content: approved ? `已采纳改动：${pendingConfirm.entries.map((e) => e.label).join('、')}` : '已拒绝这次改动，档案保持不变。',
      }]);
      await Haptics.notificationAsync(approved ? Haptics.NotificationFeedbackType.Success : Haptics.NotificationFeedbackType.Warning);
    } catch (cause) { setError(cause instanceof Error ? cause.message : '确认失败，请重试。'); }
    setPendingConfirm(null);
    scrollToEnd();
  }

  const placeholder = useMemo(() => ROLES.find((r) => r.key === role)?.placeholder ?? '说点什么…', [role]);

  return <>
    <Stack.Screen options={{ headerShown: true, title: ROLES.find((r) => r.key === role)?.label ?? '求职教练', headerBackTitle: '返回' }} />
    <KeyboardAvoidingView style={styles.flex} behavior="padding">
      {!ready ? <View style={styles.center}><ActivityIndicator color={theme.colors.primary} /><Text style={styles.muted}>正在准备对话…</Text></View> : <>
        {mockId && progress ? <MockProgressBar progress={progress} /> : null}
        <FlatList
          ref={listRef}
          data={bubbles}
          keyExtractor={(item) => item.id}
          contentContainerStyle={styles.listContent}
          onContentSizeChange={scrollToEnd}
          ListEmptyComponent={<View style={styles.empty}>
            <Ionicons name={role === 'coach-mock' ? 'mic-outline' : 'document-text-outline'} size={30} color={theme.colors.primary} />
            <Text style={styles.emptyTitle}>{role === 'coach-mock' ? '开始一场模拟面试' : '把经历说给教练听'}</Text>
            <Text style={styles.emptyBody}>{role === 'coach-mock' ? '面试官会逐题提问并追问，结束时生成复盘报告。' : '教练会一次问一个问题，帮你把职业经历整理成档案。'}</Text>
          </View>}
          renderItem={({ item }) => <BubbleView bubble={item} />}
        />
        {error ? <View style={styles.notice}><Text style={styles.noticeText}>{error}</Text></View> : null}
        {endedMockId ? <View style={styles.endedRow}>
          <Text style={styles.endedText}>本场面试结束了，报告由独立评审生成，通常需要一两分钟。</Text>
          <Pressable accessibilityRole="button" onPress={() => router.push({ pathname: '/report/[sessionId]', params: { sessionId: endedMockId } })} style={styles.endedLink}><Text style={styles.endedLinkText}>查看报告 ›</Text></Pressable>
        </View> : null}
        {pendingConfirm ? <ConfirmCard entries={pendingConfirm.entries} onDecide={(ok) => void decide(ok)} /> : null}
        {statusText ? <View style={styles.statusRow}><ActivityIndicator size="small" color={theme.colors.primary} /><Text style={styles.statusText}>{statusText}</Text></View> : null}
        <View style={[styles.composer, { paddingBottom: Math.max(insets.bottom, 12) }]}>
          <TextInput
            style={styles.input} value={draft} onChangeText={setDraft} placeholder={placeholder} placeholderTextColor="#98A2B3"
            multiline submitBehavior="newline" editable={!sending}
          />
          {sending
            ? <Pressable accessibilityRole="button" onPress={() => void stop()} style={[styles.sendBtn, styles.stopBtn]}><Text style={styles.sendText}>停止</Text></Pressable>
            : <Pressable accessibilityRole="button" disabled={!draft.trim()} onPress={() => void send(draft)} style={[styles.sendBtn, !draft.trim() && styles.dim]}><Ionicons name="arrow-up" size={20} color="#FFFFFF" /></Pressable>}
        </View>
      </>}
    </KeyboardAvoidingView>
  </>;
}

/** A proposed patch is dotted payload paths to new values. Show the leaf label AND the value the
 * coach wants to write, not just the field name — approving blind is not consent. */
type PatchEntry = { label: string; value: string };

function summarizePatch(patch: Record<string, unknown> | undefined): PatchEntry[] {
  if (!patch) return [];
  return Object.entries(patch).map(([path, value]) => {
    const leaf = path.split('.').pop() ?? path;
    return { label: FIELD_LABELS[leaf] ?? leaf, value: describePatchValue(value) };
  });
}

function describePatchValue(value: unknown): string {
  if (typeof value === 'string') return value;
  if (Array.isArray(value)) return value.map((item) => describePatchValue(item)).join('；');
  if (value === null || value === undefined) return '（清空）';
  if (typeof value === 'object') {
    const entries = Object.entries(value as Record<string, unknown>);
    return entries.map(([k, v]) => `${FIELD_LABELS[k] ?? k}：${describePatchValue(v)}`).join('；');
  }
  return String(value);
}

const FIELD_LABELS: Record<string, string> = {
  name: '姓名', email: '邮箱', phone: '电话', location: '所在地', summary: '个人概述',
  highlights: '工作成果', scope: '职责范围', company: '公司', title: '职位', skills: '技能',
};

function MockProgressBar({ progress }: { progress: MockProgress }) {
  const stage = STAGE_LABELS[progress.stage] ?? progress.stage;
  const ratio = progress.main_limit ? Math.min(progress.asked_main / progress.main_limit, 1) : 0;
  return <View style={styles.mockBar}>
    <View style={styles.mockBarTop}>
      <Text style={styles.mockBarStage}>阶段：{stage}</Text>
      <Text style={styles.mockBarCount}>{progress.asked_main}/{progress.main_limit} 主题{progress.remaining_main ? ` · 还剩 ${progress.remaining_main} 题` : ''}</Text>
    </View>
    <View style={styles.mockTrack}><View style={[styles.mockFill, { width: `${ratio * 100}%` }]} /></View>
  </View>;
}

function ConfirmCard({ entries, onDecide }: { entries: PatchEntry[]; onDecide: (approved: boolean) => void }) {
  return <View style={styles.confirmCard}>
    <Text style={styles.confirmTitle}>教练建议修改档案</Text>
    {entries.length ? entries.map((entry, i) => <View key={`${entry.label}_${i}`} style={styles.confirmEntry}>
      <Text style={styles.confirmLabel}>{entry.label}</Text>
      <Text style={styles.confirmValue}>{entry.value}</Text>
    </View>) : <Text style={styles.confirmBody}>教练想更新你的档案内容。</Text>}
    <View style={styles.confirmRow}>
      <Pressable accessibilityRole="button" onPress={() => onDecide(false)} style={styles.confirmReject}><Text style={styles.confirmRejectText}>拒绝</Text></Pressable>
      <Pressable accessibilityRole="button" onPress={() => onDecide(true)} style={styles.confirmAccept}><Text style={styles.confirmAcceptText}>采纳</Text></Pressable>
    </View>
  </View>;
}

function BubbleView({ bubble }: { bubble: Bubble }) {
  if (bubble.role === 'system') {
    return <View style={styles.systemRow}><Text style={styles.systemText}>{bubble.content}</Text></View>;
  }
  if (bubble.role === 'assistant') {
    return <View style={[styles.row, styles.rowLeft]}>
      <View style={[styles.bubble, styles.bubbleAssistant]}>
        {bubble.content ? <Text style={styles.text}>{bubble.content}</Text>
          : <View style={styles.typingRow}><ActivityIndicator size="small" color={theme.colors.primary} /><Text style={styles.muted}>{bubble.pending ? '正在回答…' : '（本轮没有输出）'}</Text></View>}
        {bubble.failed ? <Text style={styles.bubbleError}>本轮未完成，可重新发送。</Text> : null}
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
