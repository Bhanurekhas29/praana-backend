import { useRouter } from 'expo-router';
import { Image, StyleSheet, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

import { AppText, Button } from '@/components/ui';
import { colors, fonts, space } from '@/theme';

export default function Welcome() {
  const router = useRouter();
  return (
    <View style={styles.page}>
      <SafeAreaView edges={['top']} style={styles.hero}>
        <View style={styles.ring1} />
        <View style={styles.ring2} />
        <Image source={require('../../assets/logo.png')} style={styles.logo} />
        <AppText variant="title" style={{ color: colors.white, marginTop: space.lg }}>Praana</AppText>
        <AppText style={{ color: colors.white, opacity: 0.9, marginTop: 4 }}>Breathe. Move. Be well.</AppText>
      </SafeAreaView>

      <SafeAreaView edges={['bottom']} style={styles.bottom}>
        <AppText variant="title" style={{ textAlign: 'center', fontSize: 25 }}>Welcome to Praana</AppText>
        <AppText style={{ textAlign: 'center', opacity: 0.7, marginTop: 6, marginBottom: space.xxl }}>
          Yoga, breathwork and live classes for your body and mind.
        </AppText>
        <Button title="Create an account" onPress={() => router.push('/register')} />
        <Button title="Log in" variant="secondary" onPress={() => router.push('/login')} style={{ marginTop: space.md }} />
        <AppText variant="small" style={{ textAlign: 'center', marginTop: space.lg, lineHeight: 19 }}>
          By continuing you agree to our{' '}
          <AppText variant="small" accessibilityRole="link" style={{ fontFamily: fonts.bold, color: colors.forest, textDecorationLine: 'underline' }} onPress={() => router.push('/terms')}>Terms</AppText>
          {' '}and{' '}
          <AppText variant="small" accessibilityRole="link" style={{ fontFamily: fonts.bold, color: colors.forest, textDecorationLine: 'underline' }} onPress={() => router.push('/privacy')}>Privacy Policy</AppText>.
        </AppText>
      </SafeAreaView>
    </View>
  );
}

const styles = StyleSheet.create({
  page: { flex: 1, backgroundColor: colors.cream },
  hero: { flex: 1.1, backgroundColor: colors.sage, alignItems: 'center', justifyContent: 'center', borderBottomLeftRadius: 48, borderBottomRightRadius: 48, overflow: 'hidden' },
  logo: { width: 110, height: 110, borderRadius: 30 },
  ring1: { position: 'absolute', top: -70, right: -70, width: 220, height: 220, borderRadius: 110, backgroundColor: 'rgba(255,255,255,0.08)' },
  ring2: { position: 'absolute', bottom: -90, left: -60, width: 200, height: 200, borderRadius: 100, backgroundColor: 'rgba(255,255,255,0.06)' },
  bottom: { padding: space.xl, paddingTop: space.xxl },
});
