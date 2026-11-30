import { useState } from 'react';
import { KeyboardAvoidingView, Modal, Platform, Pressable, ScrollView, StyleSheet, View } from 'react-native';

import { api, ApiError } from '@/api';
import { useAuth } from '@/auth/AuthContext';
import { colors } from '@/theme';

import { AppText, Button, ErrorBanner, TextField } from './ui';

/** A bottom sheet that asks for the password before the account is deleted for good. */
export function DeleteAccount({ onClose }: { onClose: () => void }) {
  const { signOut } = useAuth();
  const [password, setPassword] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function remove() {
    if (busy) return;
    if (!password) {
      setError('Enter your password to confirm.');
      return;
    }
    setBusy(true);
    setError(null);
    try {
      await api.deleteAccount(password);
      await signOut(); // clears the saved login on this phone and goes back to the Welcome screen
    } catch (e) {
      setError(e instanceof ApiError && e.code === 'network' ? 'No connection. Your account was not deleted.' : e instanceof ApiError ? e.message : 'Something went wrong. Please try again.');
      setBusy(false);
    }
  }

  return (
    <Modal visible transparent animationType="slide" onRequestClose={() => { if (!busy) onClose(); }}>
      <Pressable style={styles.shade} onPress={() => { if (!busy) onClose(); }}>
        <KeyboardAvoidingView behavior={Platform.OS === 'ios' ? 'padding' : undefined} style={{ width: '100%' }}>
          <Pressable style={styles.sheet} onPress={() => undefined}>
            <View style={styles.grab} />
            <AppText variant="heading" style={{ fontSize: 20, marginBottom: 6 }}>Delete your account?</AppText>
            <ScrollView keyboardShouldPersistTaps="handled" style={{ maxHeight: 420 }}>
              <AppText style={{ opacity: 0.8, lineHeight: 21, marginBottom: 6 }}>
                This removes your profile, practice history, favourites and settings. It cannot be undone, and any plan you have ends.
              </AppText>
              <AppText variant="small" style={{ lineHeight: 19, marginBottom: 14 }}>
                Payment records are kept only as long as the law requires.
              </AppText>
              <ErrorBanner message={error} />
              <TextField label="Your password" value={password} onChangeText={(v) => { setPassword(v); setError(null); }} secure
                autoCapitalize="none" autoComplete="current-password" textContentType="password" returnKeyType="done" onSubmitEditing={remove} />
            </ScrollView>
            <Button title="Delete my account" variant="danger" onPress={remove} loading={busy} />
            <Button title="Keep my account" variant="ghost" onPress={onClose} disabled={busy} style={{ marginTop: 6 }} />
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
