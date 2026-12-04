import { useState } from 'react';
import { ActivityIndicator, StyleSheet, Text, View } from 'react-native';
import { Stack, useLocalSearchParams } from 'expo-router';
import { Button } from 'react-native-paper';
import WebView from 'react-native-webview';
import { useI18n } from '../i18n';
import type { MessageKey } from '../i18n/types';
import { theme } from '../theme';

type LegalDoc = 'privacy' | 'terms' | 'membership-terms';

const DOC_PATHS: Record<LegalDoc, string> = {
  privacy: '/privacy',
  terms: '/terms',
  'membership-terms': '/membership-terms',
};

const DOC_TITLES: Record<LegalDoc, MessageKey> = {
  privacy: 'legal.privacy',
  terms: 'legal.terms',
  'membership-terms': 'legal.membershipTerms',
};

const API_BASE = process.env.EXPO_PUBLIC_API_BASE_URL?.replace(/\/$/, '');

/** The public site origin, derived from the API base (which ends in /api/v1). The legal pages
 * are served by the web app on the same host; hardcoding a second host would drift. */
function siteOrigin(): string | null {
  if (!API_BASE) return null;
  const origin = API_BASE.replace(/\/api\/v1$/, '');
  return origin && origin !== API_BASE ? origin : null;
}

function isLegalDoc(value: string | undefined): value is LegalDoc {
  return value === 'privacy' || value === 'terms' || value === 'membership-terms';
}

export default function LegalRoute() {
  const { doc } = useLocalSearchParams<{ doc?: string }>();
  const { t } = useI18n();
  const [attempt, setAttempt] = useState(0);
  const [loading, setLoading] = useState(true);
  const [failed, setFailed] = useState(false);

  const legalDoc = isLegalDoc(doc) ? doc : null;
  const origin = siteOrigin();
  const title = legalDoc ? t(DOC_TITLES[legalDoc]) : t('legal.headerTitle');
  const url = legalDoc && origin ? `${origin}${DOC_PATHS[legalDoc]}` : null;

  return <>
    <Stack.Screen options={{ headerShown: true, title, headerBackTitle: t('common.back') }} />
    <View style={styles.body}>
      {!legalDoc ? <Notice text={t('legal.missingDoc')} /> : null}
      {legalDoc && !url ? <Notice text={t('legal.baseUrlMissing')} /> : null}
      {url ? (
        <>
          {failed ? (
            <View style={styles.center}>
              <Text style={styles.error}>{t('legal.loadError')}</Text>
              <Button mode="text" onPress={() => { setFailed(false); setLoading(true); setAttempt((value) => value + 1); }}>
                {t('legal.retry')}
              </Button>
            </View>
          ) : (
            <WebView
              key={attempt}
              source={{ uri: url }}
              style={styles.web}
              onLoadEnd={() => setLoading(false)}
              onError={() => { setLoading(false); setFailed(true); }}
              startInLoadingState={false}
            />
          )}
          {loading && !failed ? <View pointerEvents="none" style={styles.loadingOverlay}><ActivityIndicator color={theme.colors.primary} /></View> : null}
        </>
      ) : null}
    </View>
  </>;
}

function Notice({ text }: { text: string }) {
  return <View style={styles.center}><Text style={styles.error}>{text}</Text></View>;
}

const styles = StyleSheet.create({
  body: { flex: 1, backgroundColor: theme.colors.background },
  web: { flex: 1, backgroundColor: theme.colors.background },
  center: { flex: 1, alignItems: 'center', justifyContent: 'center', gap: 10, padding: 24 },
  error: { color: theme.colors.danger, fontSize: 13, lineHeight: 20, textAlign: 'center' },
  loadingOverlay: { position: 'absolute', top: 0, right: 0, bottom: 0, left: 0, alignItems: 'center', justifyContent: 'center', backgroundColor: theme.colors.background },
});
