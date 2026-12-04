import { useCallback, useEffect, useRef, useState } from 'react';
import { StyleSheet, Text, View } from 'react-native';
import Animated, { Easing, FadeIn, FadeInDown, FadeOut, interpolate, useAnimatedStyle, useSharedValue, withRepeat, withTiming, ZoomIn } from 'react-native-reanimated';
import { Redirect } from 'expo-router';
import * as SplashScreen from 'expo-splash-screen';
import { useAuth } from '../auth/AuthProvider';
import { useI18n } from '../i18n';
import { theme } from '../theme';

// Hold the native splash only until this screen has drawn its first frame. Holding it until
// auth resolves (the old rule) covered the whole brand animation: /auth/context takes seconds
// on this network, so the splash faded out onto an already-finished screen.
SplashScreen.preventAutoHideAsync().catch(() => {});
SplashScreen.setOptions({ duration: 320, fade: true });

const MIN_BRAND_MS = 1800;
const EXIT_MS = 320;

export default function IndexRoute() {
  const { status } = useAuth();
  const { t } = useI18n();
  const [drawn, setDrawn] = useState(false);
  const [minElapsed, setMinElapsed] = useState(false);
  const [go, setGo] = useState(false);
  const hidden = useRef(false);

  const onDrawn = useCallback(() => {
    if (drawn) return;
    setDrawn(true);
    // Reveal the brand screen the instant it exists, auth pending or not.
    if (!hidden.current) { hidden.current = true; void SplashScreen.hideAsync(); }
  }, [drawn]);

  useEffect(() => {
    const timer = setTimeout(() => setMinElapsed(true), MIN_BRAND_MS);
    return () => clearTimeout(timer);
  }, []);

  // Derived, not state: the exit begins as soon as the screen has drawn, the minimum time is up,
  // and auth answered. Only the hand-off to the route is timed.
  const leaving = drawn && minElapsed && status !== 'loading';

  useEffect(() => {
    if (!leaving) return;
    const timer = setTimeout(() => setGo(true), EXIT_MS);
    return () => clearTimeout(timer);
  }, [leaving]);

  return (
    <View style={styles.root} onLayout={onDrawn}>
      <Animated.View style={styles.safe} exiting={leaving ? FadeOut.duration(EXIT_MS) : undefined}>
        <Animated.View entering={ZoomIn.duration(560).springify().damping(12)} style={styles.disc}>
          <Text style={styles.discText}>JC</Text>
        </Animated.View>
        <Animated.Text entering={FadeInDown.delay(460).duration(560)} style={styles.title}>{t('splash.title')}</Animated.Text>
        <Animated.Text entering={FadeInDown.delay(880).duration(560)} style={styles.subtitle}>{t('splash.subtitle')}</Animated.Text>
        <Animated.Text entering={FadeIn.delay(1240).duration(620)} style={styles.eyebrow}>{t('splash.eyebrow')}</Animated.Text>
        <ProgressBar />
        {go && status !== 'loading' ? <Redirect href={status === 'signedIn' ? '/(tabs)' : '/login'} /> : null}
      </Animated.View>
    </View>
  );
}

/** Waiting cue that reads as progress while auth is still coming back. */
function ProgressBar() {
  const slide = useSharedValue(0);
  useEffect(() => {
    slide.value = withRepeat(withTiming(1, { duration: 1150, easing: Easing.inOut(Easing.quad) }), -1, false);
  }, [slide]);
  // Track is 92 wide; the 46-wide highlight travels its own width past both edges.
  const style = useAnimatedStyle(() => ({ transform: [{ translateX: interpolate(slide.value, [0, 1], [-46, 138]) }] }));
  return (
    <Animated.View entering={FadeIn.delay(980).duration(620)} style={styles.progressTrack}>
      <Animated.View style={[styles.progressFill, style]} />
    </Animated.View>
  );
}

const styles = StyleSheet.create({
  // Full-bleed background behind the animated content, so the first composited frame already
  // matches the native splash and the reveal is seamless.
  root: { flex: 1, backgroundColor: theme.colors.primary },
  safe: { flex: 1, alignItems: 'center', justifyContent: 'center', paddingHorizontal: 32 },
  disc: { width: 104, height: 104, borderRadius: 52, backgroundColor: 'rgba(255,255,255,0.14)', borderWidth: 1, borderColor: 'rgba(255,255,255,0.28)', alignItems: 'center', justifyContent: 'center', marginBottom: 36 },
  discText: { color: '#FFFFFF', fontSize: 36, fontWeight: '800', letterSpacing: 0.5 },
  title: { color: '#FFFFFF', fontSize: 30, lineHeight: 42, fontWeight: '700', textAlign: 'center' },
  subtitle: { color: 'rgba(255,255,255,0.86)', fontSize: 14, marginTop: 18, letterSpacing: 0.5 },
  eyebrow: { color: 'rgba(255,255,255,0.55)', fontSize: 10, fontWeight: '800', letterSpacing: 2.4, marginTop: 44 },
  progressTrack: { width: 92, height: 3, borderRadius: 2, backgroundColor: 'rgba(255,255,255,0.18)', marginTop: 26, overflow: 'hidden' },
  progressFill: { position: 'absolute', top: 0, bottom: 0, left: 0, width: 46, borderRadius: 2, backgroundColor: 'rgba(255,255,255,0.8)' },
});
