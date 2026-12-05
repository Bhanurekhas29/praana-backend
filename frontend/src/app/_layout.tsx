import { Nunito_400Regular, Nunito_600SemiBold, Nunito_700Bold, Nunito_800ExtraBold } from '@expo-google-fonts/nunito';
import { Poppins_600SemiBold, useFonts } from '@expo-google-fonts/poppins';
import { Stack } from 'expo-router';
import * as SplashScreen from 'expo-splash-screen';
import { StatusBar } from 'expo-status-bar';
import { useEffect } from 'react';
import { Image, Platform, View } from 'react-native';
import { SafeAreaProvider } from 'react-native-safe-area-context';

import { AuthProvider, useAuth } from '@/auth/AuthContext';
import { VerifyEmail } from '@/components/VerifyEmail';
import { AppText, Button, Centered, Loading } from '@/components/ui';

SplashScreen.preventAutoHideAsync();

// When the member is signed out, the first screen is the breathing intro (it moves on to Welcome by itself).
export const unstable_settings = { anchor: 'intro' };

export default function RootLayout() {
  const [loaded, error] = useFonts({ Poppins_600SemiBold, Nunito_400Regular, Nunito_600SemiBold, Nunito_700Bold, Nunito_800ExtraBold });

  useEffect(() => {
    if (loaded || error) SplashScreen.hideAsync();
  }, [loaded, error]);

  if (!loaded && !error) return null;

  return (
    <SafeAreaProvider>
      <AuthProvider>
        <StatusBar style="dark" />
        {/* In a web browser the app is shown as a phone-width column in the middle of the page */}
        <View style={{ flex: 1, backgroundColor: Platform.OS === 'web' ? '#E9E2D6' : undefined, alignItems: 'center' }}>
          <View style={{ flex: 1, width: '100%', maxWidth: Platform.OS === 'web' ? 480 : undefined, overflow: 'hidden' }}>
            <Gate />
          </View>
        </View>
      </AuthProvider>
    </SafeAreaProvider>
  );
}

/** Shows the right screens for the member's state: signed in, signed out, or checking. */
function Gate() {
  const { status, user, retry } = useAuth();

  if (status === 'loading') return <Loading />;

  if (status === 'offline') {
    return (
      <Centered>
        <Image source={require('../../assets/logo.png')} style={{ width: 72, height: 72, borderRadius: 20, marginBottom: 20 }} />
        <AppText variant="heading" style={{ textAlign: 'center', marginBottom: 8 }}>No connection</AppText>
        <AppText style={{ textAlign: 'center', opacity: 0.75, marginBottom: 24 }}>We could not reach Praana. Check your internet and try again.</AppText>
        <Button title="Try again" onPress={retry} style={{ alignSelf: 'stretch' }} />
      </Centered>
    );
  }

  // A new member (or one who changed their email) must enter the 6-digit code before using the app.
  if (status === 'signedIn' && user && !user.email_verified) return <VerifyEmail />;

  return (
    <Stack screenOptions={{ headerShown: false }}>
      <Stack.Protected guard={status === 'signedIn'}>
        <Stack.Screen name="(tabs)" />
        <Stack.Screen name="asana/[id]" />
        <Stack.Screen name="video/[id]" />
        <Stack.Screen name="gallery" />
        <Stack.Screen name="plans" />
        <Stack.Screen name="favorites" />
        <Stack.Screen name="help" />
        <Stack.Screen name="payments" />
      </Stack.Protected>
      <Stack.Protected guard={status === 'signedOut'}>
        <Stack.Screen name="intro" />
        <Stack.Screen name="welcome" />
        <Stack.Screen name="login" />
        <Stack.Screen name="register" />
        <Stack.Screen name="forgot-password" />
      </Stack.Protected>
      {/* opened from the password reset email (praana://reset-password?uid=..&token=..), signed in or not */}
      <Stack.Screen name="reset-password" />
      {/* the legal pages open from the sign-up screen and from Profile, so they are always available */}
      <Stack.Screen name="terms" />
      <Stack.Screen name="privacy" />
    </Stack>
  );
}
