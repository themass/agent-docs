import { Redirect, Tabs } from 'expo-router';
import { ActivityIndicator, Text, View } from 'react-native';
import { useAuth } from '../../auth/AuthProvider';
import { theme } from '../../theme';

export default function TabLayout() {
  const { status } = useAuth();
  if (status === 'loading') return <View style={{ flex: 1, alignItems: 'center', justifyContent: 'center' }}><ActivityIndicator color={theme.colors.primary} /></View>;
  if (status !== 'signedIn') return <Redirect href="/login" />;
  return <Tabs screenOptions={{ headerShown: false, tabBarActiveTintColor: theme.colors.primary, tabBarInactiveTintColor: theme.colors.muted, tabBarStyle: { height: 66, paddingTop: 7, paddingBottom: 8, borderTopColor: theme.colors.border, backgroundColor: theme.colors.surface }, tabBarLabelStyle: { fontSize: 11, fontWeight: '600' } }}>
    <Tabs.Screen name="index" options={{ title: '首页', tabBarLabel: '首页', tabBarIcon: ({ focused }) => <Text style={{ color: focused ? theme.colors.primary : theme.colors.muted, fontSize: 18 }}>⌂</Text> }} />
    <Tabs.Screen name="profile" options={{ title: '简历', tabBarLabel: '简历', tabBarIcon: ({ focused }) => <Text style={{ color: focused ? theme.colors.primary : theme.colors.muted, fontSize: 17 }}>▤</Text> }} />
    <Tabs.Screen name="applications" options={{ title: '求职', tabBarLabel: '求职', tabBarIcon: ({ focused }) => <Text style={{ color: focused ? theme.colors.primary : theme.colors.muted, fontSize: 17 }}>◎</Text> }} />
    <Tabs.Screen name="interview" options={{ title: '面试', tabBarLabel: '面试', tabBarIcon: ({ focused }) => <Text style={{ color: focused ? theme.colors.primary : theme.colors.muted, fontSize: 17 }}>✳</Text> }} />
  </Tabs>;
}
