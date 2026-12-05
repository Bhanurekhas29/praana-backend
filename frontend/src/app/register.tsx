import { useRouter } from 'expo-router';
import { useState } from 'react';
import { Pressable, Text, View } from 'react-native';

import { ApiError } from '@/api';
import { useAuth } from '@/auth/AuthContext';
import { AuthLogo, AppText, Button, ErrorBanner, LinkText, Screen, TextField } from '@/components/ui';
import { colors, fonts, space } from '@/theme';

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

      <View style={{ backgroundColor: colors.white, borderRadius: 16, borderWidth: 1.5, borderColor: errors.terms ? '#C4553F' : agreed ? colors.sage : '#E9E0D0', padding: 14 }}>
        <Pressable onPress={() => { setAgreed(!agreed); setErrors((e) => ({ ...e, terms: undefined })); }} accessibilityRole="checkbox" accessibilityState={{ checked: agreed }}
          accessibilityLabel="I agree to Praana's terms" style={{ flexDirection: 'row', alignItems: 'center', gap: 12 }}>
          <View style={{ width: 24, height: 24, borderRadius: 7, alignItems: 'center', justifyContent: 'center', borderWidth: 2, borderColor: colors.sage, backgroundColor: agreed ? colors.sage : colors.white }}>
            {agreed && <Text style={{ color: colors.white, fontSize: 15, fontFamily: fonts.bold }}>✓</Text>}
          </View>
          <AppText style={{ flex: 1, fontSize: 15 }}>I agree to Praana's terms</AppText>
        </Pressable>
        <View style={{ flexDirection: 'row', gap: 8, marginTop: 10, marginLeft: 36 }}>
          {([['Terms', '/terms'], ['Privacy', '/privacy']] as const).map(([label, path]) => (
            <Pressable key={label} onPress={() => router.push(path)} accessibilityRole="link" accessibilityLabel={`Read the ${label}`} hitSlop={6}
              style={{ backgroundColor: colors.mist, paddingHorizontal: 14, paddingVertical: 6, borderRadius: 14 }}>
              <Text style={{ fontFamily: fonts.bold, fontSize: 13, color: colors.forest }}>{label}</Text>
            </Pressable>
          ))}
        </View>
      </View>
      {!!errors.terms && <AppText variant="small" style={{ color: '#C4553F', marginTop: 6, opacity: 1 }}>{errors.terms}</AppText>}

      <Button title="Create account" onPress={submit} loading={busy} style={{ marginTop: space.xl }} />

      <View style={{ flexDirection: 'row', justifyContent: 'center', gap: 6, marginTop: space.xxl }}>
        <AppText>Already have an account?</AppText>
        <LinkText onPress={() => router.replace('/login')}>Log in</LinkText>
      </View>
    </Screen>
  );
}
