import { useRouter } from 'expo-router';
import { useState } from 'react';
import { View } from 'react-native';

import { ApiError } from '@/api';
import { useAuth } from '@/auth/AuthContext';
import { AuthLogo, AppText, Button, ErrorBanner, LinkText, Screen, TextField } from '@/components/ui';
import { space } from '@/theme';

export default function Login() {
  const { signIn } = useAuth();
  const router = useRouter();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [fieldErrors, setFieldErrors] = useState<{ email?: string; password?: string }>({});

  async function submit() {
    const problems: { email?: string; password?: string } = {};
    if (!email.trim()) problems.email = 'Enter your email.';
    if (!password) problems.password = 'Enter your password.';
    setFieldErrors(problems);
    setError(null);
    if (Object.keys(problems).length) return;

    setBusy(true);
    try {
      await signIn(email, password); // the gate then moves to the Home screen by itself
    } catch (e) {
      setError(e instanceof ApiError ? e.message : 'Something went wrong. Please try again.');
      setBusy(false);
    }
  }

  return (
    <Screen style={{ flexGrow: 1, justifyContent: 'center' }}>
      <AuthLogo />
      <AppText variant="title" style={{ marginTop: space.xl, textAlign: 'center' }}>Welcome back</AppText>
      <AppText style={{ opacity: 0.7, marginBottom: space.xxl, textAlign: 'center' }}>Log in to continue your practice</AppText>

      <ErrorBanner message={error} />
      <TextField label="Email" value={email} onChangeText={setEmail} error={fieldErrors.email} placeholder="you@example.com"
        autoCapitalize="none" autoComplete="email" keyboardType="email-address" textContentType="emailAddress" returnKeyType="next" />
      <TextField label="Password" value={password} onChangeText={setPassword} error={fieldErrors.password} placeholder="Your password"
        secure autoCapitalize="none" autoComplete="password" textContentType="password" returnKeyType="go" onSubmitEditing={submit} />

      <View style={{ alignItems: 'flex-end', marginTop: -6, marginBottom: space.lg }}>
        <LinkText onPress={() => router.push('/forgot-password')}>Forgot password?</LinkText>
      </View>

      <Button title="Log in" onPress={submit} loading={busy} />

      <View style={{ flexDirection: 'row', justifyContent: 'center', gap: 6, marginTop: space.xxl }}>
        <AppText>New to Praana?</AppText>
        <LinkText onPress={() => router.replace('/register')}>Create an account</LinkText>
      </View>
    </Screen>
  );
}
