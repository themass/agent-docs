import { Stack } from 'expo-router';
import { StatusBar } from 'expo-status-bar';
import { useEffect } from 'react';
import { GestureHandlerRootView } from 'react-native-gesture-handler';
import { BottomSheetModalProvider } from '@gorhom/bottom-sheet';
import { SafeAreaProvider } from 'react-native-safe-area-context';
import { DefaultTheme, PaperProvider, type MD3Theme } from 'react-native-paper';
import { AuthProvider } from '../auth/AuthProvider';
import { I18nProvider } from '../i18n';
import { setupPushNotifications, syncPushOnLaunch } from '../notifications/push';
import { theme } from '../theme';

const paperTheme: MD3Theme = {
  ...DefaultTheme,
  colors: {
    ...DefaultTheme.colors,
    primary: theme.colors.primary,
    onPrimary: '#FFFFFF',
    primaryContainer: theme.colors.primarySoft,
    onPrimaryContainer: theme.colors.ink,
    background: theme.colors.background,
    onBackground: theme.colors.ink,
    surface: theme.colors.surface,
    onSurface: theme.colors.ink,
    surfaceVariant: theme.colors.background,
    onSurfaceVariant: theme.colors.muted,
    error: theme.colors.danger,
    outline: theme.colors.border,
    outlineVariant: theme.colors.border,
  },
};

/** Installs the notification handler/listener and re-registers a push token the user opted into
 * on a previous launch. Must sit inside I18nProvider so any thrown error copy is translated. */
function PushBootstrap() {
  useEffect(() => {
    setupPushNotifications();
    void syncPushOnLaunch();
  }, []);
  return null;
}

export default function RootLayout() {
  return <GestureHandlerRootView style={{ flex: 1 }}><I18nProvider><PushBootstrap /><SafeAreaProvider><AuthProvider><PaperProvider theme={paperTheme}><BottomSheetModalProvider>
    <StatusBar style="dark" />
    <Stack screenOptions={{ headerShown: false, contentStyle: { backgroundColor: theme.colors.background } }} />
  </BottomSheetModalProvider></PaperProvider></AuthProvider></SafeAreaProvider></I18nProvider></GestureHandlerRootView>;
}
