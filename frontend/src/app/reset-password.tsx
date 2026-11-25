import { useLocalSearchParams, useRouter } from 'expo-router';
import { useState } from 'react';

import { api, ApiError } from '@/api';
import { useAuth } from '@/auth/AuthContext';
import { AuthLogo, AppText, Button, ErrorBanner, LinkText, Screen, SuccessBanner, TextField } from '@/components/ui';
import { space } from '@/theme';

/** Opened by the link in the reset email: praana://reset-password?uid=...&token=... */
export default function ResetPassword() {
  const { uid, token } = useLocalSearchParams<{ uid?: string; token?: string }>();
  const { status } = useAuth();
  const router = useRouter();
  const [password, setPassword] = useState('');
  const [repeat, setRepeat] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [done, setDone] = useState<string | null>(null);

  function leave() {
    router.replace(status === 'signedIn' ? '/' : '/login');
  }

  async function submit() {
    setError(null);
    if (!uid || !token) return setError('This link is incomplete. Please use the link from your email, or ask for a new one.');
    if (password.length < 8) return setError('Use at least 8 characters.');
    if (password !== repeat) return setError('The two passwords do not match.');
    setBusy(true);
    try {
      const res = await api.resetPassword({ uid, token, password });
      setDone(res.detail);
    } catch (e) {
      setError(e instanceof ApiError ? e.fields.password?.[0] ?? e.fields.token?.[0] ?? e.message : 'Something went wrong. Please try again.');
    } finally {
      setBusy(false);
    }
  }

  return (
    <Screen style={{ flexGrow: 1, justifyContent: 'center' }}>
      <AuthLogo />
      <AppText variant="title" style={{ marginTop: space.xl, textAlign: 'center' }}>Choose a new password</AppText>
      <AppText style={{ opacity: 0.7, marginBottom: space.xxl, textAlign: 'center' }}>Pick something you have not used before.</AppText>

      <ErrorBanner message={error} />
      <SuccessBanner message={done} />

      {done ? (
        <Button title={status === 'signedIn' ? 'Continue' : 'Go to log in'} onPress={leave} />
      ) : (
        <>
          <TextField label="New password" value={password} onChangeText={setPassword} secure autoCapitalize="none" autoComplete="new-password" textContentType="newPassword" placeholder="At least 8 characters" />
          <TextField label="Repeat new password" value={repeat} onChangeText={setRepeat} secure autoCapitalize="none" autoComplete="new-password" textContentType="newPassword" placeholder="Type it again" onSubmitEditing={submit} />
          <Button title="Change password" onPress={submit} loading={busy} />
          <AppText style={{ textAlign: 'center', marginTop: space.xxl }}>
            <LinkText onPress={leave}>Cancel</LinkText>
          </AppText>
        </>
      )}
    </Screen>
  );
}
