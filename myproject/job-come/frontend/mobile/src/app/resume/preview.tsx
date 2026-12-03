import { useEffect, useState } from 'react';
import { ActivityIndicator, Pressable, StyleSheet, Text, View } from 'react-native';
import { router, Stack, useLocalSearchParams } from 'expo-router';
import { Ionicons } from '@expo/vector-icons';
import { Button, Text as PaperText } from 'react-native-paper';
import WebView from 'react-native-webview';
import { getResumeVersionHtml } from '../../api/resumeApi';
import { theme } from '../../theme';

/**
 * The selected version's content as the server renders it. Fetched with the session cookie and
 * handed to a WebView as a string (not a URL): the endpoint requires the cookie, which the
 * WebView's own network stack would not send. JavaScript stays off — the HTML is a resume, not
 * an app, and a resume that runs scripts is an export defect, not a feature.
 */
export default function ResumePreviewRoute() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const [error, setError] = useState<string | null>(null);

  return <>
    <Stack.Screen options={{ headerShown: true, title: '版本预览', headerBackTitle: '版本列表', headerLeft: () => (
      <Pressable accessibilityRole="button" onPress={() => router.back()} hitSlop={12}>
        <Ionicons name="chevron-back" size={22} color={theme.colors.ink} />
      </Pressable>
    )}} />
    <View style={styles.body}>
      {id ? <VersionPreview key={id} id={id} onFailed={(message) => setError(message)} /> : null}
      {!id ? <View style={styles.center}><PaperText style={styles.error}>缺少版本号。</PaperText><Button mode="text" onPress={() => router.back()}>返回版本列表</Button></View> : null}
      {error ? <View style={styles.center}><PaperText style={styles.error}>{error}</PaperText><Button mode="text" onPress={() => router.back()}>返回版本列表</Button></View> : null}
    </View>
  </>;
}

/** Fetches the server-rendered HTML with the session cookie and renders it in a script-free
 * WebView. Remounted per version by the parent's `key`, so a changed selection always starts
 * from a fresh fetch. */
function VersionPreview({ id, onFailed }: { id: string; onFailed: (message: string) => void }) {
  const [html, setHtml] = useState<string | null>(null);

  useEffect(() => {
    let mounted = true;
    getResumeVersionHtml(id).then((value) => { if (mounted) setHtml(value); })
      .catch((cause: unknown) => { if (mounted) onFailed(cause instanceof Error ? cause.message : '暂时无法读取这一版的内容。'); });
    return () => { mounted = false; };
    // onFailed fires once per failed fetch; identity churn is not a fetch trigger.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [id]);

  if (!html) {
    return <View style={styles.center}><ActivityIndicator color={theme.colors.primary} /><Text style={styles.muted}>正在渲染这一版…</Text></View>;
  }
  return <WebView source={{ html }} javaScriptEnabled={false} originWhitelist={['*']} style={styles.webView} startSizingFromViewportSize />;
}

const styles = StyleSheet.create({
  body: { flex: 1, backgroundColor: theme.colors.background },
  center: { flex: 1, alignItems: 'center', justifyContent: 'center', gap: 10, padding: 24 },
  muted: { color: theme.colors.muted, fontSize: 12.5 },
  error: { color: theme.colors.danger, fontSize: 13, textAlign: 'center', lineHeight: 20 },
  webView: { flex: 1 },
});
