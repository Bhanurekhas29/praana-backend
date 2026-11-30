import { useState, type ReactNode } from 'react';
import {
  ActivityIndicator, Image, KeyboardAvoidingView, Platform, Pressable, ScrollView, StyleSheet, Text, TextInput,
  View, type StyleProp, type TextInputProps, type TextStyle, type ViewStyle,
} from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

import { colors, fonts, radius, shadow, space } from '@/theme';

// ------------------------------------------------------------------ text
type Variant = 'title' | 'heading' | 'body' | 'small' | 'label';
const textStyles: Record<Variant, TextStyle> = {
  title: { fontFamily: fonts.heading, fontSize: 28, color: colors.ink },
  heading: { fontFamily: fonts.heading, fontSize: 19, color: colors.ink },
  body: { fontFamily: fonts.body, fontSize: 16, color: colors.ink, lineHeight: 23 },
  small: { fontFamily: fonts.semi, fontSize: 13, color: colors.ink, opacity: 0.7 },
  label: { fontFamily: fonts.bold, fontSize: 13, color: colors.forest },
};

export function AppText({ variant = 'body', style, ...props }: { variant?: Variant } & React.ComponentProps<typeof Text>) {
  return <Text {...props} style={[textStyles[variant], style]} />;
}

/** The Praana logo shown at the top of the sign-in screens. */
export function AuthLogo() {
  return (
    <Image
      source={require('../../assets/logo.png')}
      style={{ width: 84, height: 84, borderRadius: 24, alignSelf: 'center', marginBottom: space.xl }}
      accessibilityLabel="Praana"
    />
  );
}

// ------------------------------------------------------------------ screen wrapper
export function Screen({ children, scroll = true, style }: { children: ReactNode; scroll?: boolean; style?: StyleProp<ViewStyle> }) {
  const body = scroll ? (
    <ScrollView contentContainerStyle={[styles.screenBody, style]} keyboardShouldPersistTaps="handled" showsVerticalScrollIndicator={false}>
      {children}
    </ScrollView>
  ) : (
    <View style={[styles.screenBody, { flex: 1 }, style]}>{children}</View>
  );
  return (
    <SafeAreaView style={styles.screen} edges={['top', 'left', 'right']}>
      <KeyboardAvoidingView style={{ flex: 1 }} behavior={Platform.OS === 'ios' ? 'padding' : undefined}>
        {body}
      </KeyboardAvoidingView>
    </SafeAreaView>
  );
}

// ------------------------------------------------------------------ buttons
export function Button({
  title, onPress, loading, disabled, variant = 'primary', style,
}: {
  title: string; onPress: () => void; loading?: boolean; disabled?: boolean;
  variant?: 'primary' | 'secondary' | 'gold' | 'ghost' | 'danger'; style?: StyleProp<ViewStyle>;
}) {
  const off = disabled || loading;
  return (
    <Pressable
      accessibilityRole="button"
      onPress={onPress}
      disabled={off}
      style={({ pressed }) => [styles.button, buttonColors[variant], off && { opacity: 0.5 }, pressed && { transform: [{ scale: 0.98 }] }, style]}
    >
      {loading ? <ActivityIndicator color={variant === 'primary' || variant === 'danger' ? colors.white : colors.forest} /> : <Text style={[styles.buttonText, { color: buttonText[variant] }]}>{title}</Text>}
    </Pressable>
  );
}
const buttonColors: Record<string, ViewStyle> = {
  primary: { backgroundColor: colors.sage },
  secondary: { backgroundColor: colors.mist },
  gold: { backgroundColor: colors.saffron },
  ghost: { backgroundColor: 'transparent' },
  danger: { backgroundColor: colors.error },
};
const buttonText: Record<string, string> = { primary: colors.white, secondary: colors.forest, gold: colors.ink, ghost: colors.forest, danger: colors.white };

export function LinkText({ children, onPress }: { children: ReactNode; onPress: () => void }) {
  return (
    <Pressable onPress={onPress} accessibilityRole="link" hitSlop={8}>
      <Text style={{ fontFamily: fonts.bold, color: colors.forest, textDecorationLine: 'underline' }}>{children}</Text>
    </Pressable>
  );
}

// ------------------------------------------------------------------ form fields
export function TextField({
  label, error, secure, style, ...input
}: { label: string; error?: string; secure?: boolean; style?: StyleProp<ViewStyle> } & TextInputProps) {
  const [hidden, setHidden] = useState(!!secure);
  return (
    <View style={[{ marginBottom: space.lg }, style]}>
      <Text style={[textStyles.label, { marginLeft: 4, marginBottom: 6 }]}>{label}</Text>
      <View>
        <TextInput
          {...input}
          secureTextEntry={hidden}
          placeholderTextColor={colors.lock}
          style={[styles.input, !!error && { borderColor: colors.error }, secure && { paddingRight: 64 }]}
        />
        {secure && (
          <Pressable onPress={() => setHidden((h) => !h)} style={styles.eye} hitSlop={8} accessibilityRole="button" accessibilityLabel={hidden ? 'Show password' : 'Hide password'}>
            <Text style={{ fontFamily: fonts.bold, fontSize: 13, color: colors.sage }}>{hidden ? 'Show' : 'Hide'}</Text>
          </Pressable>
        )}
      </View>
      {!!error && <Text style={styles.fieldError}>{error}</Text>}
    </View>
  );
}

export function ErrorBanner({ message }: { message?: string | null }) {
  if (!message) return null;
  return (
    <View style={styles.banner} accessibilityRole="alert">
      <Text style={{ fontFamily: fonts.semi, color: colors.error, fontSize: 14 }}>{message}</Text>
    </View>
  );
}

export function SuccessBanner({ message }: { message?: string | null }) {
  if (!message) return null;
  return (
    <View style={[styles.banner, { backgroundColor: colors.mist }]}>
      <Text style={{ fontFamily: fonts.semi, color: colors.forest, fontSize: 14 }}>{message}</Text>
    </View>
  );
}

export function Checkbox({ checked, onChange, children }: { checked: boolean; onChange: (v: boolean) => void; children: ReactNode }) {
  return (
    <Pressable onPress={() => onChange(!checked)} style={{ flexDirection: 'row', alignItems: 'flex-start', gap: 12 }} accessibilityRole="checkbox" accessibilityState={{ checked }}>
      <View style={[styles.box, checked && { backgroundColor: colors.sage }]}>{checked && <Text style={{ color: colors.white, fontSize: 14, fontFamily: fonts.bold }}>✓</Text>}</View>
      <View style={{ flex: 1 }}>{children}</View>
    </Pressable>
  );
}

// ------------------------------------------------------------------ small pieces
export function Badge({ plan, style }: { plan: 'free' | 'pro'; style?: StyleProp<ViewStyle> }) {
  return (
    <View style={[styles.badge, { backgroundColor: plan === 'pro' ? colors.saffron : colors.mist }, style]}>
      <Text style={{ fontFamily: fonts.extra, fontSize: 11, letterSpacing: 0.4, color: plan === 'pro' ? colors.ink : colors.forest }}>{plan === 'pro' ? 'PRO' : 'FREE'}</Text>
    </View>
  );
}

export function Card({ children, style }: { children: ReactNode; style?: StyleProp<ViewStyle> }) {
  return <View style={[styles.card, style]}>{children}</View>;
}

export function Centered({ children }: { children: ReactNode }) {
  return <View style={{ flex: 1, alignItems: 'center', justifyContent: 'center', padding: space.xxl, backgroundColor: colors.cream }}>{children}</View>;
}

export function Loading() {
  return (
    <Centered>
      <ActivityIndicator size="large" color={colors.sage} />
    </Centered>
  );
}

export function ErrorState({ message, onRetry }: { message: string; onRetry: () => void }) {
  return (
    <Centered>
      <AppText variant="heading" style={{ textAlign: 'center', marginBottom: 8 }}>Something went wrong</AppText>
      <AppText style={{ textAlign: 'center', opacity: 0.75, marginBottom: space.xl }}>{message}</AppText>
      <Button title="Try again" onPress={onRetry} style={{ alignSelf: 'stretch' }} />
    </Centered>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: colors.cream },
  screenBody: { padding: space.xl, paddingBottom: 40 },
  button: { borderRadius: radius.pill, paddingVertical: 15, paddingHorizontal: 22, alignItems: 'center', justifyContent: 'center', minHeight: 52 },
  buttonText: { fontFamily: fonts.heading, fontSize: 16 },
  input: {
    backgroundColor: colors.white, borderWidth: 2, borderColor: colors.mist, borderRadius: radius.input,
    paddingHorizontal: 16, paddingVertical: Platform.OS === 'ios' ? 14 : 11, fontFamily: fonts.semi, fontSize: 16, color: colors.ink,
  },
  eye: { position: 'absolute', right: 14, top: 0, bottom: 0, justifyContent: 'center' },
  fieldError: { fontFamily: fonts.semi, color: colors.error, fontSize: 12.5, marginTop: 4, marginLeft: 4 },
  banner: { backgroundColor: colors.errorBg, borderRadius: 14, padding: 12, marginBottom: space.lg },
  box: { width: 24, height: 24, borderRadius: 7, borderWidth: 2, borderColor: colors.sage, backgroundColor: colors.white, alignItems: 'center', justifyContent: 'center', marginTop: 1 },
  badge: { borderRadius: radius.pill, paddingHorizontal: 10, paddingVertical: 3, alignSelf: 'flex-start' },
  card: { backgroundColor: colors.white, borderRadius: radius.card, padding: space.lg, ...shadow },
});
