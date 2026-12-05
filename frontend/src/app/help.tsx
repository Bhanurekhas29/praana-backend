import { Ionicons } from '@expo/vector-icons';
import { useRouter } from 'expo-router';
import { useCallback, useEffect, useState } from 'react';
import { KeyboardAvoidingView, Linking, Platform, Pressable, ScrollView, Text, TextInput, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

import { api, ApiError, type Faq, type SupportRequest, type SupportTopic } from '@/api';
import { AppText, Button, Card, ErrorBanner, LinkText, SuccessBanner } from '@/components/ui';
import { dateOf } from '@/lib/format';
import { mailtoLink, MAX_MESSAGE, messageProblem, statusLabel, supportErrorMessage, topicLabel, TOPICS } from '@/lib/support';
import { colors, fonts, radius, shadow, space } from '@/theme';

export default function Help() {
  const router = useRouter();
  const back = () => (router.canGoBack() ? router.back() : router.replace('/'));

  const [faqs, setFaqs] = useState<Faq[]>([]);
  const [email, setEmail] = useState('');
  const [faqError, setFaqError] = useState(false);
  const [open, setOpen] = useState<number | null>(null);
  const [mine, setMine] = useState<SupportRequest[]>([]);

  const [topic, setTopic] = useState<SupportTopic>('other');
  const [message, setMessage] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [sent, setSent] = useState<string | null>(null);

  const load = useCallback(async () => {
    const [f, m] = await Promise.allSettled([api.faqs(), api.supportRequests()]);
    if (f.status === 'fulfilled') {
      setFaqs(f.value.data);
      setEmail(f.value.meta.support_email);
      setFaqError(false);
    } else {
      setFaqError(true);
    }
    if (m.status === 'fulfilled') setMine(m.value.data);
  }, []);

  useEffect(() => { load(); }, [load]);

  async function send() {
    if (busy) return;
    const problem = messageProblem(message);
    if (problem) {
      setError(problem);
      return;
    }
    setBusy(true);
    setError(null);
    setSent(null);
    try {
      const res = await api.sendSupport({ topic, message: message.trim() });
      setMine((old) => [res.data, ...old]);
      setMessage('');
      setSent(`Thank you. We got your message (${res.data.reference}) and will reply by email and here.`);
    } catch (e) {
      setError(e instanceof ApiError ? supportErrorMessage(e.code, e.message) : supportErrorMessage(undefined, ''));
    } finally {
      setBusy(false);
    }
  }

  return (
    <SafeAreaView edges={['top']} style={{ flex: 1, backgroundColor: colors.cream }}>
      <View style={{ flexDirection: 'row', alignItems: 'center', gap: 12, paddingHorizontal: space.xl, paddingTop: space.md, paddingBottom: space.md }}>
        <Pressable onPress={back} style={{ width: 42, height: 42, borderRadius: 21, backgroundColor: colors.white, alignItems: 'center', justifyContent: 'center', ...shadow }} accessibilityRole="button" accessibilityLabel="Back">
          <Ionicons name="chevron-back" size={24} color={colors.forest} />
        </Pressable>
        <View style={{ flex: 1 }}>
          <AppText variant="title" style={{ fontSize: 24 }} accessibilityRole="header">Help & support</AppText>
          <AppText variant="small" style={{ fontSize: 13 }}>Answers, or write to us</AppText>
        </View>
      </View>

      <KeyboardAvoidingView style={{ flex: 1 }} behavior={Platform.OS === 'ios' ? 'padding' : undefined}>
        <ScrollView contentContainerStyle={{ padding: space.xl, paddingTop: space.sm, paddingBottom: 60 }} keyboardShouldPersistTaps="handled" showsVerticalScrollIndicator={false}>
          <AppText variant="heading" style={{ fontSize: 19, marginBottom: space.md }}>Common questions</AppText>
          {faqError && <AppText variant="small" style={{ marginBottom: space.md }}>Could not load the questions. Pull back and open this screen again, or write to us below.</AppText>}
          <Card style={{ padding: 0, overflow: 'hidden' }}>
            {faqs.map((f, i) => {
              const on = open === f.id;
              return (
                <View key={f.id} style={i > 0 ? { borderTopWidth: 1, borderTopColor: '#EFE6D6' } : undefined}>
                  <Pressable onPress={() => setOpen(on ? null : f.id)} accessibilityRole="button" accessibilityState={{ expanded: on }}
                    style={{ flexDirection: 'row', alignItems: 'center', gap: 10, padding: 16 }}>
                    <Text style={{ flex: 1, fontFamily: fonts.bold, fontSize: 15, color: colors.ink, lineHeight: 21 }}>{f.question}</Text>
                    <Ionicons name={on ? 'chevron-up' : 'chevron-down'} size={20} color={colors.sage} />
                  </Pressable>
                  {on && <AppText style={{ paddingHorizontal: 16, paddingBottom: 16, lineHeight: 22, opacity: 0.85 }}>{f.answer}</AppText>}
                </View>
              );
            })}
          </Card>

          <AppText variant="heading" style={{ fontSize: 19, marginTop: space.xxl, marginBottom: space.sm }}>Still need help?</AppText>
          <AppText variant="small" style={{ marginBottom: space.md }}>Tell us what happened. We reply by email, usually within 2 working days.</AppText>

          <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: 8, marginBottom: space.md }}>
            {TOPICS.map((t) => {
              const on = topic === t.id;
              return (
                <Pressable key={t.id} onPress={() => setTopic(t.id)} accessibilityRole="radio" accessibilityState={{ selected: on }}
                  style={{ paddingHorizontal: 14, paddingVertical: 8, borderRadius: radius.pill, backgroundColor: on ? colors.sage : colors.white, borderWidth: 1.5, borderColor: on ? colors.sage : '#E9E0D0' }}>
                  <Text style={{ fontFamily: fonts.bold, fontSize: 13, color: on ? colors.white : colors.ink }}>{t.label}</Text>
                </Pressable>
              );
            })}
          </View>

          <TextInput
            value={message}
            onChangeText={(v) => { setMessage(v); setError(null); }}
            placeholder="Write your message here"
            placeholderTextColor={colors.lock}
            multiline
            maxLength={MAX_MESSAGE}
            accessibilityLabel="Your message"
            style={{ minHeight: 120, textAlignVertical: 'top', backgroundColor: colors.white, borderRadius: radius.input, borderWidth: 1.5, borderColor: '#E9E0D0', padding: 14, fontFamily: fonts.body, fontSize: 15, color: colors.ink }}
          />
          <Text style={{ alignSelf: 'flex-end', fontFamily: fonts.body, fontSize: 12, color: colors.ink, opacity: 0.5, marginTop: 4, marginBottom: space.md }}>{message.length}/{MAX_MESSAGE}</Text>
          <ErrorBanner message={error} />
          <SuccessBanner message={sent} />
          <Button title="Send message" onPress={send} loading={busy} />

          {mine.length > 0 && (
            <>
              <AppText variant="heading" style={{ fontSize: 19, marginTop: space.xxl, marginBottom: space.md }}>Your messages</AppText>
              {mine.map((m) => (
                <Card key={m.id} style={{ marginBottom: space.md }}>
                  <View style={{ flexDirection: 'row', justifyContent: 'space-between', gap: 8 }}>
                    <Text style={{ fontFamily: fonts.extra, fontSize: 13, color: colors.forest }}>{m.reference} · {topicLabel(m.topic)}</Text>
                    <Text style={{ fontFamily: fonts.bold, fontSize: 12, color: m.status === 'answered' ? colors.sage : colors.ink, opacity: m.status === 'answered' ? 1 : 0.6 }}>{statusLabel(m.status)}</Text>
                  </View>
                  <AppText variant="small" style={{ marginTop: 2 }}>{dateOf(m.created_at)}</AppText>
                  <AppText style={{ marginTop: 8, lineHeight: 21 }}>{m.message}</AppText>
                  {!!m.reply && (
                    <View style={{ backgroundColor: colors.mist, borderRadius: 14, padding: 12, marginTop: 10 }}>
                      <Text style={{ fontFamily: fonts.extra, fontSize: 12, color: colors.forest, marginBottom: 4 }}>OUR REPLY</Text>
                      <AppText style={{ lineHeight: 21 }}>{m.reply}</AppText>
                    </View>
                  )}
                </Card>
              ))}
            </>
          )}

          <View style={{ marginTop: space.xxl, paddingTop: space.lg, borderTopWidth: 1, borderTopColor: '#E9E0D0', alignItems: 'center', gap: 10 }}>
            {!!email && (
              <>
                <AppText variant="small">Prefer email?</AppText>
                <LinkText onPress={() => Linking.openURL(mailtoLink(email)).catch(() => undefined)}>{email}</LinkText>
              </>
            )}
            <View style={{ flexDirection: 'row', gap: 18, marginTop: 6 }}>
              <LinkText onPress={() => router.push('/terms')}>Terms</LinkText>
              <LinkText onPress={() => router.push('/privacy')}>Privacy</LinkText>
            </View>
          </View>
        </ScrollView>
      </KeyboardAvoidingView>
    </SafeAreaView>
  );
}
