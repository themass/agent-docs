import { router } from 'expo-router';
import { Pressable, ScrollView, StyleSheet, Text, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { useAuth } from '../../auth/AuthProvider';
import { useGreeting } from '../../hooks/useGreeting';
import { theme } from '../../theme';

export default function HomeRoute() {
  const { user, logout, activeProfileId } = useAuth();
  const greeting = useGreeting(activeProfileId, user?.display_name);
  return <SafeAreaView style={styles.safe} edges={['top']}><ScrollView contentContainerStyle={styles.content}>
    <View style={styles.top}><View><Text style={styles.wordmark}>JOBCOME</Text><Text style={styles.greeting}>{greeting}</Text></View><Pressable accessibilityRole="button" accessibilityLabel="退出登录" onPress={() => void logout()} style={styles.avatar}><Text style={styles.avatarText}>{(user?.display_name || user?.email || 'J').slice(0, 1).toUpperCase()}</Text></Pressable></View>
    <Text style={styles.subtitle}>每一步准备，都离下一份工作更近。</Text>
    <View style={styles.hero}><View style={styles.heroOrb} /><Text style={styles.heroEyebrow}>你的求职工作台</Text><Text style={styles.heroTitle}>{activeProfileId ? '准备好，继续向前。' : '先把简历准备好。'}</Text><Text style={styles.heroBody}>{activeProfileId ? '简历档案已连接，可以继续整理申请与面试计划。' : '上传一份简历，JobCome 会帮你整理成可持续完善的档案。'}</Text><Pressable accessibilityRole="button" onPress={() => router.push('/(tabs)/profile')} style={styles.heroButton}><Text style={styles.heroButtonText}>{activeProfileId ? '查看我的简历' : '开始整理简历'} <Text style={styles.heroArrow}>→</Text></Text></Pressable></View>
    <View style={styles.sectionHeading}><Text style={styles.sectionTitle}>你的求职工具</Text><Text style={styles.sectionCaption}>WORKSPACE</Text></View>
    <Action icon="01" title="简历档案" text="上传、查看和完善你的职业经历" onPress={() => router.push('/(tabs)/profile')} />
    <Action icon="02" title="申请进度" text="集中记录机会与求职进展" onPress={() => router.push('/(tabs)/applications')} />
    <Action icon="03" title="模拟面试" text="用文字练习，复盘每次回答" onPress={() => router.push('/(tabs)/interview')} />
    <Text style={styles.account}>{user?.email}</Text>
  </ScrollView></SafeAreaView>;
}
function Action({ icon, title, text, onPress }: { icon: string; title: string; text: string; onPress: () => void }) {
  return <Pressable accessibilityRole="button" onPress={onPress} style={({ pressed }) => [styles.action, pressed && styles.pressed]}><View style={styles.actionIcon}><Text style={styles.actionIconText}>{icon}</Text></View><View style={styles.actionCopy}><Text style={styles.actionTitle}>{title}</Text><Text style={styles.actionText}>{text}</Text></View><Text style={styles.chevron}>›</Text></Pressable>;
}
const styles = StyleSheet.create({
  safe: { flex: 1, backgroundColor: theme.colors.background }, content: { paddingHorizontal: 22, paddingTop: 12, paddingBottom: 30 },
  top: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between' }, wordmark: { color: theme.colors.primary, fontSize: 10, fontWeight: '800', letterSpacing: 2.1, marginBottom: 10 }, greeting: { color: theme.colors.ink, fontSize: 25, fontWeight: '700', letterSpacing: -0.4 },
  avatar: { width: 42, height: 42, borderRadius: 15, backgroundColor: theme.colors.primarySoft, alignItems: 'center', justifyContent: 'center' }, avatarText: { color: theme.colors.primary, fontSize: 15, fontWeight: '800' }, subtitle: { color: theme.colors.muted, fontSize: 14, marginTop: 7, marginBottom: 23 },
  hero: { overflow: 'hidden', backgroundColor: theme.colors.primary, borderRadius: 22, padding: 22, marginBottom: 29 }, heroOrb: { position: 'absolute', width: 185, height: 185, borderRadius: 100, right: -70, top: -82, backgroundColor: '#FFFFFF', opacity: 0.08 }, heroEyebrow: { color: '#DDD8FF', fontSize: 11, fontWeight: '700', letterSpacing: 0.8 }, heroTitle: { color: '#FFFFFF', fontSize: 23, fontWeight: '700', marginTop: 13 }, heroBody: { color: '#E6E2FF', fontSize: 13, lineHeight: 20, marginTop: 8, maxWidth: 290 }, heroButton: { alignSelf: 'flex-start', backgroundColor: '#FFFFFF', borderRadius: 12, paddingHorizontal: 15, paddingVertical: 12, marginTop: 18 }, heroButtonText: { color: theme.colors.primary, fontSize: 13, fontWeight: '700' }, heroArrow: { fontSize: 16 },
  sectionHeading: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', marginBottom: 10 }, sectionTitle: { color: theme.colors.ink, fontSize: 17, fontWeight: '700' }, sectionCaption: { color: '#98A2B3', fontSize: 9, fontWeight: '700', letterSpacing: 1.4 },
  action: { flexDirection: 'row', alignItems: 'center', backgroundColor: theme.colors.surface, borderRadius: 16, borderWidth: 1, borderColor: theme.colors.border, padding: 14, marginBottom: 9 }, pressed: { opacity: 0.75 }, actionIcon: { width: 38, height: 38, borderRadius: 12, backgroundColor: theme.colors.primarySoft, alignItems: 'center', justifyContent: 'center' }, actionIconText: { color: theme.colors.primary, fontSize: 10, fontWeight: '800' }, actionCopy: { flex: 1, marginLeft: 12 }, actionTitle: { color: theme.colors.ink, fontWeight: '700', fontSize: 14 }, actionText: { color: theme.colors.muted, fontSize: 12, marginTop: 4 }, chevron: { color: '#98A2B3', fontSize: 24, marginHorizontal: 4 }, account: { color: '#98A2B3', fontSize: 11, textAlign: 'center', marginTop: 15 },
});
