import { useEffect, useRef, useState } from 'react';

import { api, ApiError } from '@/api';
import { useAuth } from '@/auth/AuthContext';
import { colors, space } from '@/theme';

import { EditProfile } from './EditProfile';
import { AppText, AuthLogo, Button, ErrorBanner, LinkText, Screen, SuccessBanner, TextField } from './ui';

/** Shown after sign-up (or after changing the email) until the member types the 6-digit code from their inbox. */
export function VerifyEmail() {
  const { user, setMember, signOut } = useAuth();
  const [code, setCode] = useState('');
  const [busy, setBusy] = useState(false);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [info, setInfo] = useState<string | null>(null);
  const [changing, setChanging] = useState(false);
  const tried = useRef('');

  // Type the 6th digit and it checks itself.
  useEffect(() => {
    if (code.length === 6 && code !== tried.current) {
      tried.current = code;
      check(code);
    }
  }, [code]);

  if (!user) return null;

  async function check(value: string) {
    if (busy) return;
    setBusy(true);
    setError(null);
    setInfo(null);
    try {
      const res = await api.verifyEmail(value);
      setMember(res.user); // the gate in the layout now lets the member in
    } catch (e) {
      setError(e instanceof ApiError ? e.message : 'Something went wrong. Please try again.');
      setBusy(false);
    }
  }

  async function resend() {
    if (sending) return;
    setSending(true);
    setError(null);
    setInfo(null);
    try {
      await api.sendEmailCode();
      setCode('');
      tried.current = '';
      setInfo(`A new code is on its way to ${user!.email}.`);
    } catch (e) {
      setError(e instanceof ApiError ? e.message : 'Something went wrong. Please try again.');
    } finally {
      setSending(false);
    }
  }

  return (
    <Screen style={{ flexGrow: 1, justifyContent: 'center' }}>
      <AuthLogo />
      <AppText variant="title" style={{ marginTop: space.xl, textAlign: 'center' }}>Check your email</AppText>
      <AppText style={{ opacity: 0.75, marginBottom: space.xxl, textAlign: 'center' }}>
        We sent a 6-digit code to {user.email}. Type it below to verify your email.
      </AppText>

      <ErrorBanner message={error} />
      <SuccessBanner message={info} />
      <TextField
        label="6-digit code"
        value={code}
        onChangeText={(v) => setCode(v.replace(/\D/g, '').slice(0, 6))}
        placeholder="123456"
        keyboardType="number-pad"
        maxLength={6}
        autoComplete="one-time-code"
        textContentType="oneTimeCode"
        returnKeyType="done"
        onSubmitEditing={() => code.length === 6 && check(code)}
        style={{ marginBottom: space.lg }}
      />
      <Button title="Verify" onPress={() => check(code)} loading={busy} disabled={code.length !== 6} />

      <AppText variant="small" style={{ textAlign: 'center', marginTop: space.xl }}>Did not get it? Check your spam folder too. The code works for 10 minutes.</AppText>
      <AppText style={{ textAlign: 'center', marginTop: space.lg }}>
        <LinkText onPress={resend}>{sending ? 'Sending...' : 'Send a new code'}</LinkText>
      </AppText>
      <AppText style={{ textAlign: 'center', marginTop: space.lg, color: colors.ink }}>
        <LinkText onPress={() => setChanging(true)}>Wrong email? Change it</LinkText>
        {'   '}
        <LinkText onPress={() => { signOut(); }}>Log out</LinkText>
      </AppText>

      {changing && (
        <EditProfile
          user={user}
          onClose={() => setChanging(false)}
          onSaved={(u) => { setMember(u); setChanging(false); setCode(''); tried.current = ''; setInfo(u.email !== user.email ? `We sent a new code to ${u.email}.` : null); }}
        />
      )}
    </Screen>
  );
}
