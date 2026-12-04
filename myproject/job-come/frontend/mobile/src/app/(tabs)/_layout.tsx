import { Redirect, Tabs } from 'expo-router';
import { ActivityIndicator, View } from 'react-native';
import { Ionicons } from '@expo/vector-icons';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { useAuth } from '../../auth/AuthProvider';
import { useI18n } from '../../i18n';
import { theme } from '../../theme';

export default function TabLayout() {
  const { status } = useAuth();
  const { t } = useI18n();
  // The bar used a fixed height, which sat under the phone's navigation bar. The design height is
  // kept, and the safe-area inset is added below it instead of overlapping.
  const insets = useSafeAreaInsets();
  if (status === 'loading') return <View style={{ flex: 1, alignItems: 'center', justifyContent: 'center' }}><ActivityIndicator color={theme.colors.primary} /></View>;
  if (status !== 'signedIn') return <Redirect href="/login" />;
  return <Tabs screenOptions={{ headerShown: false, tabBarActiveTintColor: theme.colors.primary, tabBarInactiveTintColor: theme.colors.muted, tabBarStyle: { height: 66 + Math.max(insets.bottom, 0), paddingTop: 7, paddingBottom: Math.max(insets.bottom, 8), borderTopColor: theme.colors.border, backgroundColor: theme.colors.surface }, tabBarLabelStyle: { fontSize: 11, fontWeight: '600' } }}>
    <Tabs.Screen name="index" options={{ title: t('tabs.home'), tabBarLabel: t('tabs.home'), tabBarIcon: ({ focused }) => <Ionicons name={focused ? "home" : "home-outline"} size={24} color={focused ? theme.colors.primary : theme.colors.muted} /> }} />
    <Tabs.Screen name="profile" options={{ title: t('tabs.resume'), tabBarLabel: t('tabs.resume'), tabBarIcon: ({ focused }) => <Ionicons name={focused ? "document" : "document-outline"} size={24} color={focused ? theme.colors.primary : theme.colors.muted} /> }} />
    <Tabs.Screen name="applications" options={{ title: t('tabs.jobs'), tabBarLabel: t('tabs.jobs'), tabBarIcon: ({ focused }) => <Ionicons name={focused ? "briefcase" : "briefcase-outline"} size={24} color={focused ? theme.colors.primary : theme.colors.muted} /> }} />
    <Tabs.Screen name="interview" options={{ title: t('tabs.interview'), tabBarLabel: t('tabs.interview'), tabBarIcon: ({ focused }) => <Ionicons name={focused ? "mic" : "mic-outline"} size={24} color={focused ? theme.colors.primary : theme.colors.muted} /> }} />
  </Tabs>;
}
