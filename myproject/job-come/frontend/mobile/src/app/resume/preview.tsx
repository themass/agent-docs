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
  const [html, setHtml] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let mounted = true;
    if (!id) return;
    setLoading(true);
    getResumeVersionHtml(id).then((value) => {
      if (!mounted) return;
      setHtml(value);
    }).catch((cause: unknown) => {
      if (!mounted) return;
      setError(cause instanceof Error ? cause.message : '暂时无法读取这一版的内容。');
    }).finally(() => { if (mounted) setLoading(false); });
    return () => { mounted = false; };
  }, [id]);

  return <>
    <Stack.Screen options={{ headerShown: true, title: '版本预览', headerBackTitle: '版本列表', headerLeft: () => (
      <Pressable accessibilityRole="button" onPress={() => router.back()} hitSlop={12}>
        <Ionicons name="chevron-back" size={22} color={theme.colors.ink} />
      </Pressable>
    )}} />
    <View style={styles.body}>
      {loading ? <View style={styles.center}><ActivityIndicator color={theme.colors.primary} /><Text style={styles.muted}>正在渲染这一版…</Text></View> : null}
      {error ? <View style={styles.center}><PaperText style={styles.error}>{error}</PaperText><Button mode="text" onPress={() => router.back()}>返回版本列表</Button></View> : null}
      {html ? <WebViewSource html={html} /> : null}
    </View>
  </>;
}

function WebViewSource({ html }: { html: string }) {
  return <WebView
    source={{ html }}
    javaScriptEnabled={false}
    originWhitelist={['*']}
    style={styles.webView}
    startSizingFromViewportSize
  />;
}

const styles = StyleSheet.create({
  body: { flex: 1, backgroundColor: theme.colors.background },
  center: { flex: 1, alignItems: 'center', justifyContent: 'center', gap: 10, padding: 24 },
  muted: { color: theme.colors.muted, fontSize: 12.5 },
  error: { color: theme.colors.danger, fontSize: 13, textAlign: 'center', lineHeight: 20 },
  webView: { flex: 1 },
});
