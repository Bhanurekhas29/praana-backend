import { useRouter } from 'expo-router';
import { useEffect, useRef, useState } from 'react';
import { AccessibilityInfo, Animated, Easing, Platform, Pressable, StyleSheet, Text, View, type LayoutChangeEvent } from 'react-native';
import Svg, { Circle, Path } from 'react-native-svg';
import { SafeAreaView } from 'react-native-safe-area-context';

import { colors, fonts, space } from '@/theme';

/**
 * The first screen a signed-out member sees: one slow breath. A wave of green rises as the lotus opens
 * ("Breathe in"), then falls as it closes ("Breathe out"), and then the Welcome screen slides in.
 * (From the design mockup onboarding-v2.html.)
 */
const BREATH_MS = 3500; // in, then out: 7 seconds in all

// plays once each time the app is opened, not every time the member signs out
let introPlayed = false;

const native = Platform.OS !== 'web';
const WAVE_BACK = 'M0 34 Q100 -6 200 34 T400 34 T600 34 T800 34 V400 H0Z';
const WAVE_FRONT = 'M0 40 Q100 4 200 40 T400 40 T600 40 T800 40 V400 H0Z';

export default function Intro() {
  const router = useRouter();
  const [size, setSize] = useState({ w: 0, h: 0 });
  const [cue, setCue] = useState<'in' | 'out'>('in');
  const breath = useRef(new Animated.Value(0)).current; // 0 = out, 1 = in
  const slideBack = useRef(new Animated.Value(0)).current;
  const slideFront = useRef(new Animated.Value(0)).current;
  const fade = useRef(new Animated.Value(1)).current;
  const gone = useRef(false);

  const goOn = () => {
    if (gone.current) return;
    gone.current = true;
    introPlayed = true;
    router.replace('/welcome');
  };

  // already seen since the app opened, or the phone asks for less motion: go straight on
  useEffect(() => {
    if (introPlayed) {
      goOn();
      return;
    }
    let cancelled = false;
    AccessibilityInfo.isReduceMotionEnabled().then((reduce) => {
      if (reduce && !cancelled) goOn();
    });

    const breathing = Animated.sequence([
      Animated.timing(breath, { toValue: 1, duration: BREATH_MS, easing: Easing.inOut(Easing.sin), useNativeDriver: native }),
      Animated.timing(breath, { toValue: 0, duration: BREATH_MS, easing: Easing.inOut(Easing.sin), useNativeDriver: native }),
    ]);
    breathing.start();
    Animated.loop(Animated.timing(slideBack, { toValue: 1, duration: 6000, easing: Easing.linear, useNativeDriver: native })).start();
    Animated.loop(Animated.timing(slideFront, { toValue: 1, duration: 4500, easing: Easing.linear, useNativeDriver: native })).start();

    const swap = setTimeout(() => {
      Animated.timing(fade, { toValue: 0, duration: 300, useNativeDriver: native }).start(() => {
        setCue('out');
        Animated.timing(fade, { toValue: 1, duration: 300, useNativeDriver: native }).start();
      });
    }, BREATH_MS);
    const finish = setTimeout(goOn, BREATH_MS * 2 + 400);

    return () => {
      cancelled = true;
      clearTimeout(swap);
      clearTimeout(finish);
      breathing.stop();
      breath.stopAnimation();
      slideBack.stopAnimation();
      slideFront.stopAnimation();
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const onLayout = (e: LayoutChangeEvent) => setSize({ w: e.nativeEvent.layout.width, h: e.nativeEvent.layout.height });

  const tideHeight = size.h * 0.78;
  const rise = breath.interpolate({ inputRange: [0, 1], outputRange: [tideHeight * 0.58, tideHeight * 0.04] });
  const backX = slideBack.interpolate({ inputRange: [0, 1], outputRange: [0, -size.w] });
  const frontX = slideFront.interpolate({ inputRange: [0, 1], outputRange: [-size.w, 0] }); // the other way round
  const left = breath.interpolate({ inputRange: [0, 1], outputRange: ['20deg', '-34deg'] });
  const right = breath.interpolate({ inputRange: [0, 1], outputRange: ['-20deg', '34deg'] });
  const middle = breath.interpolate({ inputRange: [0, 1], outputRange: [0.92, 1.06] });
  const sun = breath.interpolate({ inputRange: [0, 1], outputRange: [0.3, 1] });

  const lotusSize = 200;
  const petal = (d: string, fill: string, opacity = 1) => (
    <Svg width={lotusSize} height={(lotusSize * 100) / 120} viewBox="0 0 120 100" style={StyleSheet.absoluteFill}>
      <Path d={d} fill={fill} opacity={opacity} />
    </Svg>
  );

  return (
    <View style={styles.page} onLayout={onLayout}>
      <SafeAreaView edges={['top']} style={styles.top}>
        <View style={{ flex: 1 }} />
        <Pressable onPress={goOn} hitSlop={12} accessibilityRole="button" accessibilityLabel="Skip">
          <Text style={styles.skip}>Skip</Text>
        </Pressable>
      </SafeAreaView>

      <Animated.View style={[styles.cue, { opacity: fade }]} accessibilityLiveRegion="polite">
        <Text style={styles.cueTitle}>{cue === 'in' ? 'Breathe in' : 'Breathe out'}</Text>
        <Text style={styles.cueSub}>{cue === 'in' ? 'Let your shoulders drop' : 'Slowly, all the way'}</Text>
      </Animated.View>

      {size.h > 0 && (
        <Animated.View pointerEvents="none" style={[styles.tide, { height: tideHeight, transform: [{ translateY: rise }] }]}>
          <Animated.View style={[styles.wave, { width: size.w * 2, height: tideHeight, opacity: 0.45, transform: [{ translateX: backX }] }]}>
            <Svg width="100%" height="100%" viewBox="0 0 800 400" preserveAspectRatio="none"><Path d={WAVE_BACK} fill="#8FB5A5" /></Svg>
          </Animated.View>
          <Animated.View style={[styles.wave, { width: size.w * 2, height: tideHeight, transform: [{ translateX: frontX }] }]}>
            <Svg width="100%" height="100%" viewBox="0 0 800 400" preserveAspectRatio="none"><Path d={WAVE_FRONT} fill={colors.sage} /></Svg>
          </Animated.View>

          {/* the lotus opens as you breathe in */}
          <View style={[styles.lotus, { width: lotusSize, height: (lotusSize * 100) / 120, left: (size.w - lotusSize) / 2 }]}>
            <Animated.View style={[StyleSheet.absoluteFill, { opacity: sun }]}>
              <Svg width={lotusSize} height={(lotusSize * 100) / 120} viewBox="0 0 120 100"><Circle cx="60" cy="4" r="6" fill={colors.saffron} /></Svg>
            </Animated.View>
            <Animated.View style={[StyleSheet.absoluteFill, { transformOrigin: '50% 80%', transform: [{ rotate: left }] }]}>
              {petal('M60 80 C38 72 28 46 36 24 C54 38 62 58 60 80Z', colors.cream, 0.85)}
            </Animated.View>
            <Animated.View style={[StyleSheet.absoluteFill, { transformOrigin: '50% 80%', transform: [{ rotate: right }] }]}>
              {petal('M60 80 C82 72 92 46 84 24 C66 38 58 58 60 80Z', colors.cream, 0.85)}
            </Animated.View>
            <Animated.View style={[StyleSheet.absoluteFill, { transformOrigin: '50% 80%', transform: [{ scale: middle }] }]}>
              {petal('M60 82 C42 62 42 30 60 8 C78 30 78 62 60 82Z', colors.cream)}
              {petal('M60 82 C50 64 50 40 60 22 C70 40 70 64 60 82Z', colors.saffron, 0.9)}
            </Animated.View>
          </View>
        </Animated.View>
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  page: { flex: 1, backgroundColor: colors.cream, overflow: 'hidden' },
  top: { position: 'absolute', top: 0, left: 0, right: 0, flexDirection: 'row', paddingHorizontal: space.xl, paddingTop: space.md, zIndex: 5 },
  skip: { fontFamily: fonts.bold, fontSize: 14, color: colors.forest, opacity: 0.75 },
  cue: { position: 'absolute', top: '13%', left: 0, right: 0, alignItems: 'center' },
  cueTitle: { fontFamily: fonts.heading, fontSize: 30, color: colors.forest },
  cueSub: { fontFamily: fonts.body, fontSize: 16, color: colors.ink, opacity: 0.65, marginTop: 6 },
  tide: { position: 'absolute', left: 0, right: 0, bottom: 0, overflow: 'hidden' },
  wave: { position: 'absolute', top: 0, left: 0 },
  lotus: { position: 'absolute', top: '18%' },
});
