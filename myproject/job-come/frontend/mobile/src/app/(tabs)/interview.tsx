import { useCallback, useEffect, useState } from 'react';
import { ActivityIndicator, KeyboardAvoidingView, Pressable, ScrollView, StyleSheet, Text, TextInput, View } from 'react-native';
import { router } from 'expo-router';
import { SafeAreaView } from 'react-native-safe-area-context';
import { createMockSession, getLevelRecommendation, getMockSession, listMockSessions, saveMockAnswer, completeMockSession, type InterviewLevel, type LevelRecommendation, type MockSession, type MockSessionListItem } from '../../api/interviewApi';
import { clearStoredMockSession, readStoredMockSession, saveStoredMockSession } from '../../storage/mockSessionStore';
import { useAuth } from '../../auth/AuthProvider';
import { useI18n, translate } from '../../i18n';
import { theme } from '../../theme';

export default function InterviewRoute() {
  const { activeProfileId } = useAuth();
  const { t } = useI18n();
  const [recommendation, setRecommendation] = useState<LevelRecommendation | null>(null);
  const [selectedLevel, setSelectedLevel] = useState<InterviewLevel | null>(null);
  const [sessions, setSessions] = useState<MockSessionListItem[]>([]);
  const [session, setSession] = useState<MockSession | null>(null);
  const [questionIndex, setQuestionIndex] = useState(0);
  const [answer, setAnswer] = useState('');
  const [savedLastAnswer, setSavedLastAnswer] = useState(false);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const refreshHistory = useCallback(async () => {
    if (!activeProfileId) { setSessions([]); setLoading(false); return; }
    try {
      const [level, history] = await Promise.all([getLevelRecommendation(activeProfileId), listMockSessions(activeProfileId)]);
      setRecommendation(level);
      setSelectedLevel(level.recommended);
      setSessions(history.mock_sessions);
      const draft = await readStoredMockSession(activeProfileId);
      if (draft?.profileId === activeProfileId) {
        try {
          const restored = await getMockSession(draft.sessionId);
          if (restored.status === 'active' && restored.questions.length) {
            setSession(restored);
            setQuestionIndex(Math.min(draft.questionIndex, restored.questions.length - 1));
            setSavedLastAnswer(draft.lastAnswerSaved);
            setAnswer('');
          } else await clearStoredMockSession(draft.profileId);
        } catch (cause) {
          setError(cause instanceof Error ? translate('interview.restoreFailedWithMessage', { message: cause.message }) : translate('interview.restoreFailed'));
        }
      }
    } catch (cause) { setError(cause instanceof Error ? cause.message : translate('interview.errorLoad')); }
    finally { setLoading(false); }
  }, [activeProfileId]);

  useEffect(() => {
    const timer = setTimeout(() => { void refreshHistory(); }, 0);
    return () => clearTimeout(timer);
  }, [refreshHistory]);

  const retryLoad = useCallback(() => {
    setError(null);
    setLoading(true);
    void refreshHistory();
  }, [refreshHistory]);

  const currentQuestion = session?.questions[questionIndex];

  async function start() {
    if (!activeProfileId) { setError(t('interview.noProfile')); return; }
    const level = selectedLevel ?? recommendation?.recommended;
    if (!level) { setError(t('interview.chooseLevel')); return; }
    setError(null); setBusy(true);
    try {
      const created = await createMockSession(activeProfileId, level);
      if (!created.questions.length) { setError(t('interview.noQuestions')); return; }
      try { await saveStoredMockSession({ profileId: activeProfileId, sessionId: created.id, questionIndex: 0, lastAnswerSaved: false }); }
      catch { setError(t('interview.progressStartNotSaved')); }
      setSession(created); setQuestionIndex(0); setAnswer(''); setSavedLastAnswer(false);
    } catch (cause) { setError(cause instanceof Error ? cause.message : t('interview.errorStart')); }
    finally { setBusy(false); }
  }

  async function startCoach() {
    if (!activeProfileId) { setError(t('interview.noProfile')); return; }
    const level = selectedLevel ?? recommendation?.recommended;
    if (!level) { setError(t('interview.chooseLevel')); return; }
    setError(null); setBusy(true);
    try {
      // Same contract the web flywheel uses: the session is created here, and the chat page binds it
      // through ui_context.mock_session_id on the first message (the server only resumes a binding
      // it can see, so the id must travel with the route).
      const created = await createMockSession(activeProfileId, level);
      router.push({ pathname: '/coach-chat', params: { roleId: 'coach-mock', mockSessionId: created.id } });
    } catch (cause) { setError(cause instanceof Error ? cause.message : t('interview.errorStartCoach')); }
    finally { setBusy(false); }
  }

  async function submitAnswer() {
    if (!session || !currentQuestion || (!savedLastAnswer && !answer.trim())) return;
    setError(null); setBusy(true);
    try {
      if (!savedLastAnswer) {
        await saveMockAnswer(session.id, currentQuestion.id, answer.trim());
        const nextIndex = questionIndex + 1;
        if (nextIndex < session.questions.length) {
          try { await saveStoredMockSession({ profileId: session.profile_id, sessionId: session.id, questionIndex: nextIndex, lastAnswerSaved: false }); }
          catch { setError(t('interview.answerNotSaved')); }
          setQuestionIndex(nextIndex); setAnswer('');
          return;
        }
        setSavedLastAnswer(true);
        setAnswer('');
        try { await saveStoredMockSession({ profileId: session.profile_id, sessionId: session.id, questionIndex, lastAnswerSaved: true }); }
        catch { setError(t('interview.lastAnswerNotSaved')); }
      }
      await completeMockSession(session.id);
      try { await clearStoredMockSession(session.profile_id); } catch { setError(t('interview.completedNotCleared')); }
      setSession(null);
      await refreshHistory();
      router.push({ pathname: '/report/[sessionId]', params: { sessionId: session.id } });
    } catch (cause) { setError(cause instanceof Error ? cause.message : t('interview.errorSaveAnswer')); }
    finally { setBusy(false); }
  }

  return <SafeAreaView style={styles.safe} edges={['top']}><KeyboardAvoidingView style={styles.flex} behavior="padding"><ScrollView contentContainerStyle={styles.content} keyboardShouldPersistTaps="handled">
    <Text style={styles.kicker}>{t('interview.kicker')}</Text><Text style={styles.title}>{t('interview.title')}</Text><Text style={styles.subtitle}>{t('interview.subtitle')}</Text>
    {error ? <View accessibilityRole="alert" style={styles.errorBox}><Text style={styles.errorText}>{error}</Text><Pressable accessibilityRole="button" onPress={retryLoad} style={styles.retryAction}><Text style={styles.retryText}>{t('common.retry')}</Text></Pressable></View> : null}
    {loading ? <View style={styles.loading}><ActivityIndicator color={theme.colors.primary} /><Text style={styles.body}>{t('interview.preparing')}</Text></View> : null}
    {!loading && !session && !activeProfileId ? <View style={styles.card}><Text style={styles.cardTitle}>{t('interview.noProfileTitle')}</Text><Text style={styles.body}>{t('interview.noProfileBody')}</Text></View> : null}
    {!loading && activeProfileId && !session ? <View style={styles.card}>
      <View style={styles.icon}><Text style={styles.iconText}>✳</Text></View><Text style={styles.cardTitle}>{t('interview.startTitle')}</Text><Text style={styles.body}>{t('interview.startBody')}</Text>
      {recommendation?.reason ? <Text style={styles.recommendation}>{recommendation.reason}</Text> : null}
      <Text style={styles.sectionLabel}>{t('interview.levelLabel')}</Text><View style={styles.levels}>{recommendation?.levels.map((item) => {
        const selected = (selectedLevel ?? recommendation.recommended) === item.key;
        return <Pressable key={item.key} accessibilityRole="button" accessibilityState={{ selected }} onPress={() => setSelectedLevel(item.key)} style={[styles.level, selected && styles.levelSelected]}><Text style={[styles.levelTitle, selected && styles.levelTitleSelected]}>{item.label}</Text><Text numberOfLines={2} style={[styles.levelBody, selected && styles.levelTitleSelected]}>{item.requirement}</Text></Pressable>;
      })}</View>
      <Pressable accessibilityRole="button" disabled={busy || !recommendation} onPress={() => void start()} style={[styles.primaryButton, (busy || !recommendation) && styles.dim]}>{busy ? <ActivityIndicator color="#FFFFFF" /> : <Text style={styles.primaryButtonText}>{t('interview.startWarmup')}</Text>}</Pressable>
      <Text style={styles.agentNote}>{t('interview.agentNote')}</Text>
      <Pressable accessibilityRole="button" disabled={busy} onPress={() => void startCoach()} style={[styles.agentButton, busy && styles.dim]}>{busy ? <ActivityIndicator color={theme.colors.primary} /> : <Text style={styles.agentButtonText}>{t('interview.agentButton')}</Text>}</Pressable>
    </View> : null}
    {session && currentQuestion ? <View style={styles.sessionCard}>
      <View style={styles.progressRow}><Text style={styles.progressLabel}>{t('interview.progress', { current: questionIndex + 1, total: session.questions.length })}</Text><Text style={styles.progressTag}>{t('interview.practiceTag')}</Text></View>
      <View style={styles.progressTrack}><View style={[styles.progressFill, { width: `${((questionIndex + 1) / session.questions.length) * 100}%` }]} /></View>
      <Text style={styles.question}>{currentQuestion.stem}</Text>
      <Text style={styles.prompt}>{t('interview.prompt')}</Text>
      <TextInput accessibilityLabel={t('interview.answerA11y')} editable={!savedLastAnswer} multiline textAlignVertical="top" value={answer} onChangeText={setAnswer} placeholder={t('interview.answerPlaceholder')} placeholderTextColor="#98A2B3" style={[styles.answerInput, savedLastAnswer && styles.answerSaved]} />
      <Pressable accessibilityRole="button" disabled={busy || (!savedLastAnswer && !answer.trim())} onPress={() => void submitAnswer()} style={[styles.primaryButton, (busy || (!savedLastAnswer && !answer.trim())) && styles.dim]}>{busy ? <ActivityIndicator color="#FFFFFF" /> : <Text style={styles.primaryButtonText}>{savedLastAnswer ? t('interview.retryReport') : questionIndex + 1 === session.questions.length ? t('interview.submitReport') : t('interview.saveAndNext')}</Text>}</Pressable>
    </View> : null}
    {!loading && !session && sessions.length ? <View style={styles.history}><View style={styles.historyHeader}><Text style={styles.sectionTitle}>{t('interview.recentTitle')}</Text><Text style={styles.historyHint}>{t('interview.recentHint')}</Text></View>{sessions.slice(0, 8).map((item) => <Pressable key={item.id} disabled={!item.has_report} onPress={() => router.push({ pathname: '/report/[sessionId]', params: { sessionId: item.id } })} style={styles.historyRow}><View style={styles.historyCopy}><Text style={styles.historyTitle}>{item.completed_at ? t('interview.completedPractice') : t('interview.interviewRecord')}</Text><Text style={styles.historyMeta}>{t('interview.meta', { date: item.started_at.slice(0, 10), count: item.question_count })}</Text></View><Text style={[styles.historyAction, !item.has_report && styles.disabledText]}>{item.has_report ? t('interview.view') : t('interview.generating')}</Text></Pressable>)}</View> : null}
    <Text style={styles.note}>{t('interview.note')}</Text>
  </ScrollView></KeyboardAvoidingView></SafeAreaView>;
}

const styles = StyleSheet.create({
  safe: { flex: 1, backgroundColor: theme.colors.background }, flex: { flex: 1 }, content: { paddingHorizontal: 21, paddingTop: 16, paddingBottom: 32 },
  kicker: { color: theme.colors.primary, fontSize: 10, fontWeight: '800', letterSpacing: 1.8 }, title: { color: theme.colors.ink, fontSize: 28, fontWeight: '700', marginTop: 8 }, subtitle: { color: theme.colors.muted, fontSize: 13, lineHeight: 20, marginTop: 6, marginBottom: 20 },
  card: { backgroundColor: theme.colors.surface, borderWidth: 1, borderColor: theme.colors.border, borderRadius: 20, padding: 19 }, icon: { width: 48, height: 48, borderRadius: 15, backgroundColor: theme.colors.primarySoft, alignItems: 'center', justifyContent: 'center', marginBottom: 14 }, iconText: { color: theme.colors.primary, fontSize: 24, fontWeight: '700' }, cardTitle: { color: theme.colors.ink, fontSize: 17, fontWeight: '700' }, body: { color: theme.colors.muted, fontSize: 13, lineHeight: 20, marginTop: 8 }, recommendation: { color: theme.colors.primary, fontSize: 12, lineHeight: 18, marginTop: 12 }, sectionLabel: { color: theme.colors.ink, fontSize: 12, fontWeight: '700', marginTop: 17, marginBottom: 8 }, levels: { flexDirection: 'row', flexWrap: 'wrap', gap: 8 }, level: { width: '48%', minHeight: 76, borderWidth: 1, borderColor: theme.colors.border, borderRadius: 13, padding: 10 }, levelSelected: { borderColor: theme.colors.primary, backgroundColor: theme.colors.primary }, levelTitle: { color: theme.colors.ink, fontSize: 12, fontWeight: '700' }, levelTitleSelected: { color: '#FFFFFF' }, levelBody: { color: theme.colors.muted, fontSize: 10, lineHeight: 15, marginTop: 4 },
  primaryButton: { minHeight: 50, alignItems: 'center', justifyContent: 'center', backgroundColor: theme.colors.primary, borderRadius: 13, marginTop: 17, paddingHorizontal: 14 }, primaryButtonText: { color: '#FFFFFF', fontSize: 13, fontWeight: '700' }, dim: { opacity: 0.55 }, answerSaved: { backgroundColor: '#F7F8FA' }, sessionCard: { backgroundColor: theme.colors.surface, borderWidth: 1, borderColor: theme.colors.border, borderRadius: 20, padding: 18 }, progressRow: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' }, progressLabel: { color: theme.colors.ink, fontSize: 12, fontWeight: '700' }, progressTag: { color: theme.colors.primary, fontSize: 10, fontWeight: '700' }, progressTrack: { height: 5, backgroundColor: theme.colors.primarySoft, borderRadius: 4, overflow: 'hidden', marginTop: 10 }, progressFill: { height: 5, backgroundColor: theme.colors.primary }, question: { color: theme.colors.ink, fontSize: 18, lineHeight: 27, fontWeight: '700', marginTop: 23 }, prompt: { color: theme.colors.muted, fontSize: 12, lineHeight: 18, marginTop: 8 }, answerInput: { minHeight: 155, borderWidth: 1, borderColor: theme.colors.border, borderRadius: 13, padding: 13, color: theme.colors.ink, fontSize: 14, lineHeight: 21, marginTop: 15 },
  agentNote: { color: theme.colors.muted, fontSize: 11, lineHeight: 17, marginTop: 14 },
  agentButton: { minHeight: 47, alignItems: 'center', justifyContent: 'center', borderWidth: 1, borderColor: theme.colors.primary, borderRadius: 13, marginTop: 12 },
  agentButtonText: { color: theme.colors.primary, fontSize: 13, fontWeight: '700' },
  history: { marginTop: 24 }, historyHeader: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', marginBottom: 9 }, sectionTitle: { color: theme.colors.ink, fontSize: 16, fontWeight: '700' }, historyHint: { color: theme.colors.muted, fontSize: 10 }, historyRow: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', backgroundColor: theme.colors.surface, borderWidth: 1, borderColor: theme.colors.border, borderRadius: 13, paddingHorizontal: 14, paddingVertical: 13, marginBottom: 8 }, historyCopy: { flex: 1 }, historyTitle: { color: theme.colors.ink, fontSize: 13, fontWeight: '600' }, historyMeta: { color: theme.colors.muted, fontSize: 10, marginTop: 5 }, historyAction: { color: theme.colors.primary, fontSize: 11, fontWeight: '700' }, disabledText: { color: theme.colors.muted }, note: { color: theme.colors.muted, fontSize: 11, lineHeight: 17, marginTop: 16 }, loading: { alignItems: 'center', gap: 10, paddingVertical: 40 }, errorBox: { backgroundColor: '#FEF3F2', borderRadius: 12, padding: 12, marginBottom: 12 }, errorText: { color: theme.colors.danger, fontSize: 12, lineHeight: 18 }, retryAction: { alignSelf: 'flex-start', marginTop: 8, paddingVertical: 2 }, retryText: { color: theme.colors.danger, fontSize: 12, fontWeight: '700' },
});
