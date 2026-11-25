import { useRouter } from 'expo-router';
import { useState } from 'react';

import { api, ApiError } from '@/api';
import { AuthLogo, AppText, Button, ErrorBanner, LinkText, Screen, SuccessBanner, TextField } from '@/components/ui';
import { space } from '@/theme';

export default function ForgotPassword() {
  const router = useRouter();
  const [email, setEmail] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [sent, setSent] = useState<string | null>(null);

  async function submit() {
    setError(null);
    if (!/^\S+@\S+\.\S+$/.test(email.trim())) {
      setError('Enter the email you signed up with.');
      return;
    }
    setBusy(true);
    try {
      const res = await api.forgotPassword(email);
      setSent(res.detail); // the server answers the same way whether the email has an account or not
    } catch (e) {
      setError(e instanceof ApiError ? e.message : 'Something went wrong. Please try again.');
    } finally {
      setBusy(false);
    }
  }

  return (
    <Screen style={{ flexGrow: 1, justifyContent: 'center' }}>
      <AuthLogo />
      <AppText variant="title" style={{ marginTop: space.xl, textAlign: 'center' }}>Forgot password?</AppText>
      <AppText style={{ opacity: 0.7, marginBottom: space.xxl, textAlign: 'center' }}>Enter your email and we will send you a link to choose a new password.</AppText>

      <ErrorBanner message={error} />
      <SuccessBanner message={sent} />
      <TextField label="Email" value={email} onChangeText={setEmail} placeholder="you@example.com"
        autoCapitalize="none" autoComplete="email" keyboardType="email-address" textContentType="emailAddress" returnKeyType="send" onSubmitEditing={submit} />

      <Button title={sent ? 'Send again' : 'Send reset link'} onPress={submit} loading={busy} />
      <AppText variant="small" style={{ textAlign: 'center', marginTop: space.xl }}>The link works for 24 hours.</AppText>
      <AppText style={{ textAlign: 'center', marginTop: space.xxl }}>
        <LinkText onPress={() => router.back()}>Back to log in</LinkText>
      </AppText>
    </Screen>
  );
}
