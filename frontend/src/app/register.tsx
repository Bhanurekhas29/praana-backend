import { useRouter } from 'expo-router';
import { useState } from 'react';
import { View } from 'react-native';

import { ApiError } from '@/api';
import { useAuth } from '@/auth/AuthContext';
import { AuthLogo, AppText, Button, Checkbox, ErrorBanner, LinkText, Screen, TextField } from '@/components/ui';
import { colors, fonts, space } from '@/theme';

const linkStyle = { fontFamily: fonts.bold, color: colors.forest, textDecorationLine: 'underline' as const };

type Errors = { name?: string; email?: string; password?: string; terms?: string };

export default function Register() {
  const { signUp } = useAuth();
  const router = useRouter();
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [agreed, setAgreed] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [errors, setErrors] = useState<Errors>({});

  async function submit() {
    const problems: Errors = {};
    if (!name.trim()) problems.name = 'Please enter your name.';
    if (!/^\S+@\S+\.\S+$/.test(email.trim())) problems.email = 'Enter a valid email.';
    if (password.length < 8) problems.password = 'Use at least 8 characters.';
    if (!agreed) problems.terms = 'Please accept the Terms and Privacy Policy to continue.';
    setErrors(problems);
    setError(null);
    if (Object.keys(problems).length) return;

    setBusy(true);
    try {
      await signUp({ name, email, password });
    } catch (e) {
      if (e instanceof ApiError && Object.keys(e.fields).length) {
        // show the server's message under the right box
        setErrors({ name: e.fields.name?.[0], email: e.fields.email?.[0], password: e.fields.password?.[0] });
        if (!e.fields.name && !e.fields.email && !e.fields.password) setError(e.message);
      } else {
        setError(e instanceof ApiError ? e.message : 'Something went wrong. Please try again.');
      }
      setBusy(false);
    }
  }

  return (
    <Screen style={{ flexGrow: 1, justifyContent: 'center' }}>
      <AuthLogo />
      <AppText variant="title" style={{ marginTop: space.xl, textAlign: 'center' }}>Create your account</AppText>
      <AppText style={{ opacity: 0.7, marginBottom: space.xxl, textAlign: 'center' }}>Start your calm journey today</AppText>

      <ErrorBanner message={error} />
      <TextField label="Full name" value={name} onChangeText={setName} error={errors.name} placeholder="Your name" autoComplete="name" textContentType="name" />
      <TextField label="Email" value={email} onChangeText={setEmail} error={errors.email} placeholder="you@example.com"
        autoCapitalize="none" autoComplete="email" keyboardType="email-address" textContentType="emailAddress" />
      <TextField label="Password" value={password} onChangeText={setPassword} error={errors.password} placeholder="At least 8 characters"
        secure autoCapitalize="none" autoComplete="new-password" textContentType="newPassword" />

      <Checkbox checked={agreed} onChange={setAgreed}>
        <AppText variant="small" style={{ opacity: 0.85, lineHeight: 19 }}>
          I agree to Praana's{' '}
          <AppText variant="small" accessibilityRole="link" style={linkStyle} onPress={(e) => { e?.stopPropagation?.(); router.push('/terms'); }}>Terms &amp; Conditions</AppText>
          {' '}and acknowledge the{' '}
          <AppText variant="small" accessibilityRole="link" style={linkStyle} onPress={(e) => { e?.stopPropagation?.(); router.push('/privacy'); }}>Privacy Policy</AppText>.
        </AppText>
      </Checkbox>
      {!!errors.terms && <AppText variant="small" style={{ color: '#C4553F', marginTop: 6, opacity: 1 }}>{errors.terms}</AppText>}

      <Button title="Create account" onPress={submit} loading={busy} style={{ marginTop: space.xl }} />

      <View style={{ flexDirection: 'row', justifyContent: 'center', gap: 6, marginTop: space.xxl }}>
        <AppText>Already have an account?</AppText>
        <LinkText onPress={() => router.replace('/login')}>Log in</LinkText>
      </View>
    </Screen>
  );
}
