import { useState } from 'react';
import { KeyboardAvoidingView, Modal, Platform, Pressable, ScrollView, StyleSheet, View } from 'react-native';

import { api, ApiError, type User } from '@/api';
import { changedFields, checkProfile, type ProfileErrors } from '@/lib/profile';
import { colors } from '@/theme';

import { AppText, Button, ErrorBanner, TextField } from './ui';

/** A bottom sheet to change name, email and phone. Saves only what changed. */
export function EditProfile({ user, onSaved, onClose }: { user: User; onSaved: (user: User) => void; onClose: () => void }) {
  const before = { name: user.name, email: user.email, phone: user.phone ?? '' };
  const [form, setForm] = useState(before);
  const [errors, setErrors] = useState<ProfileErrors>({});
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const set = (key: keyof typeof form) => (value: string) => {
    setForm((f) => ({ ...f, [key]: value }));
    setErrors((e) => ({ ...e, [key]: undefined }));
  };

  async function save() {
    if (busy) return;
    const problems = checkProfile(form);
    setErrors(problems);
    setError(null);
    if (Object.keys(problems).length) return;

    const changes = changedFields(before, form);
    if (!Object.keys(changes).length) {
      onClose(); // nothing changed, nothing to send
      return;
    }
    setBusy(true);
    try {
      onSaved(await api.updateMe(changes));
    } catch (e) {
      if (e instanceof ApiError && Object.keys(e.fields).length) {
        const email = e.fields.email?.[0];
        setErrors({
          name: e.fields.name?.[0],
          email: email && /already exists|already used/i.test(email) ? 'This email is already used by another account.' : email,
          phone: e.fields.phone?.[0],
        });
        if (!e.fields.name && !e.fields.email && !e.fields.phone) setError(e.message);
      } else {
        setError(e instanceof ApiError ? e.message : 'Something went wrong. Please try again.');
      }
      setBusy(false);
    }
  }

  return (
    <Modal visible transparent animationType="slide" onRequestClose={() => { if (!busy) onClose(); }}>
      <Pressable style={styles.shade} onPress={() => { if (!busy) onClose(); }}>
        <KeyboardAvoidingView behavior={Platform.OS === 'ios' ? 'padding' : undefined} style={{ width: '100%' }}>
          <Pressable style={styles.sheet} onPress={() => undefined}>
            <View style={styles.grab} />
            <AppText variant="heading" style={{ fontSize: 20, marginBottom: 12 }}>Edit profile</AppText>
            <ScrollView keyboardShouldPersistTaps="handled" style={{ maxHeight: 420 }}>
              <ErrorBanner message={error} />
              <TextField label="Full name" value={form.name} onChangeText={set('name')} error={errors.name} autoComplete="name" textContentType="name" returnKeyType="next" />
              <TextField label="Email" value={form.email} onChangeText={set('email')} error={errors.email} autoCapitalize="none" autoComplete="email" keyboardType="email-address" textContentType="emailAddress" returnKeyType="next" />
              <TextField label="Phone (optional)" value={form.phone} onChangeText={set('phone')} error={errors.phone} keyboardType="phone-pad" autoComplete="tel" textContentType="telephoneNumber" returnKeyType="done" onSubmitEditing={save} />
            </ScrollView>
            <Button title="Save changes" onPress={save} loading={busy} />
            <Button title="Cancel" variant="ghost" onPress={onClose} disabled={busy} style={{ marginTop: 6 }} />
          </Pressable>
        </KeyboardAvoidingView>
      </Pressable>
    </Modal>
  );
}

const styles = StyleSheet.create({
  shade: { flex: 1, backgroundColor: 'rgba(31,58,61,0.5)', justifyContent: 'flex-end' },
  sheet: { backgroundColor: colors.cream, borderTopLeftRadius: 28, borderTopRightRadius: 28, padding: 22, paddingTop: 14, paddingBottom: 26, width: '100%', maxWidth: 480, alignSelf: 'center' },
  grab: { width: 44, height: 5, borderRadius: 3, backgroundColor: colors.blush, alignSelf: 'center', marginBottom: 14 },
});
