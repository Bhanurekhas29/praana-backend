import { Ionicons } from '@expo/vector-icons';
import { useLocalSearchParams, useRouter } from 'expo-router';
import { useCallback, useEffect, useState } from 'react';
import { ActivityIndicator, Pressable, ScrollView, StyleSheet, Text, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

import { api, ApiError, type AsanaDetail, type BadgeBrief } from '@/api';
import { Notice, ProNotice } from '@/components/Notice';
import { PoseArt } from '@/components/PoseArt';
import { AppText, Badge, Button, ErrorState } from '@/components/ui';
import { colors, fonts, radius, shadow, space } from '@/theme';

export default function AsanaDetailScreen() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const router = useRouter();
  const [asana, setAsana] = useState<AsanaDetail | null>(null);
  const [error, setError] = useState<ApiError | null>(null);
  const [step, setStep] = useState(0);
  const [favorite, setFavorite] = useState(false);
  const [finishing, setFinishing] = useState(false);
  const [done, setDone] = useState<{ minutes: number; badges: BadgeBrief[] } | null>(null);
  const [message, setMessage] = useState<string | null>(null);

  const load = useCallback(async () => {
    setError(null);
    setAsana(null);
    try {
      const data = await api.asana(id);
      setAsana(data);
      setFavorite(data.is_favorite);
      setStep(0);
    } catch (e) {
      setError(e instanceof ApiError ? e : new ApiError(0, 'Something went wrong. Please try again.'));
    }
  }, [id]);

  useEffect(() => {
    load();
  }, [load]);

  const back = () => (router.canGoBack() ? router.back() : router.replace('/asanas'));

  async function toggleFavorite() {
    if (!asana) return;
    const next = !favorite;
    setFavorite(next); // show the change straight away, undo it if the server says no
    try {
      if (next) await api.addFavorite('asana', asana.id);
      else await api.removeFavorite('asana', asana.id);
    } catch (e) {
      setFavorite(!next);
      setMessage(e instanceof ApiError ? e.message : 'Could not save that. Please try again.');
    }
  }

  async function finish() {
    if (!asana) return;
    setFinishing(true);
    try {
      const res = await api.logPractice({ kind: 'asana', asana_id: asana.id, minutes: asana.duration_min });
      setDone({ minutes: res.practice.minutes, badges: res.new_badges });
    } catch (e) {
      setMessage(e instanceof ApiError ? e.message : 'Could not save your practice. Please try again.');
    } finally {
      setFinishing(false);
    }
  }

  // ---- not loaded yet, or could not be opened
  if (error) {
    if (error.code === 'pro_required') {
      return (
        <SafeAreaView style={styles.page}>
          <ProNotice visible title="This is a Pro asana" text="Upgrade to unlock every asana with step-by-step pictures." buttonLabel="Go back" onClose={back} />
        </SafeAreaView>
      );
    }
    return (
      <SafeAreaView style={styles.page}>
        <ErrorState message={error.status === 404 ? 'This pose is no longer available.' : error.message} onRetry={error.status === 404 ? back : load} />
      </SafeAreaView>
    );
  }
  if (!asana) {
    return (
      <SafeAreaView style={[styles.page, { alignItems: 'center', justifyContent: 'center' }]}>
        <ActivityIndicator size="large" color={colors.sage} />
      </SafeAreaView>
    );
  }

  const steps = asana.steps;
  const current = steps[step];
  const last = step === steps.length - 1;

  return (
    <SafeAreaView style={styles.page} edges={['top']}>
      {/* header */}
      <View style={styles.header}>
        <Pressable onPress={back} style={styles.round} accessibilityRole="button" accessibilityLabel="Back"><Ionicons name="chevron-back" size={24} color={colors.forest} /></Pressable>
        <View style={{ flex: 1 }}>
          <AppText variant="heading" style={{ fontSize: 21 }} numberOfLines={1}>{asana.name}</AppText>
          <Text style={styles.sanskrit}>{asana.sanskrit_name}</Text>
        </View>
        <Badge plan={asana.access} />
        <Pressable onPress={toggleFavorite} style={styles.round} accessibilityRole="button" accessibilityLabel={favorite ? 'Remove from favourites' : 'Save to favourites'} accessibilityState={{ selected: favorite }}>
          <Ionicons name={favorite ? 'heart' : 'heart-outline'} size={22} color={favorite ? colors.saffron : colors.forest} />
        </Pressable>
      </View>

      <ScrollView contentContainerStyle={{ padding: space.xl, paddingBottom: 120 }} showsVerticalScrollIndicator={false}>
        {/* the picture */}
        <View style={styles.stage}>
          <View style={styles.halo} />
          <PoseArt name={asana.name} size={200} step={steps.length ? step : undefined} imageUri={current?.image ?? asana.cover_image} />
          {steps.length > 0 && (
            <View style={styles.stepPill}><Text style={{ fontFamily: fonts.bold, color: colors.white, fontSize: 12 }}>Step {step + 1} of {steps.length}</Text></View>
          )}
        </View>

        <View style={{ flexDirection: 'row', gap: 8, flexWrap: 'wrap', marginTop: space.md }}>
          {[asana.level_label, asana.duration_text, `${steps.length} ${steps.length === 1 ? 'step' : 'steps'}`].map((t) => (
            <View key={t} style={styles.info}><Text style={{ fontFamily: fonts.extra, fontSize: 12.5, color: colors.forest }}>{t}</Text></View>
          ))}
        </View>

        {steps.length > 0 && current && (
          <>
            <View style={{ flexDirection: 'row', gap: 6, marginTop: space.lg }}>
              {steps.map((s, i) => (
                <Pressable key={s.step_no} onPress={() => setStep(i)} hitSlop={{ top: 10, bottom: 10 }} style={{ flex: 1 }} accessibilityRole="button" accessibilityLabel={`Go to step ${i + 1}`}>
                  <View style={{ height: 6, borderRadius: 4, backgroundColor: i < step ? colors.sage : i === step ? colors.saffron : colors.blush }} />
                </Pressable>
              ))}
            </View>
            <AppText variant="heading" style={{ marginTop: space.lg, marginBottom: 4 }}>{step + 1}. {current.title}</AppText>
            <AppText style={{ opacity: 0.88 }}>{current.instruction}</AppText>
            {!!current.breathing_cue && (
              <View style={styles.cue}>
                <Ionicons name="leaf-outline" size={20} color={colors.sage} />
                <Text style={{ fontFamily: fonts.extra, fontSize: 14, color: colors.forest, flex: 1 }}>{current.breathing_cue}</Text>
              </View>
            )}
          </>
        )}

        {asana.benefits.length > 0 && (
          <>
            <AppText variant="heading" style={{ fontSize: 16, marginTop: space.xxl, marginBottom: space.md }}>Benefits</AppText>
            <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: 8 }}>
              {asana.benefits.map((b) => (
                <View key={b} style={styles.benefit}><Text style={{ fontFamily: fonts.extra, fontSize: 13, color: colors.white }}>{b}</Text></View>
              ))}
            </View>
          </>
        )}

        {!!asana.safety_tip && (
          <>
            <AppText variant="heading" style={{ fontSize: 16, marginTop: space.xxl, marginBottom: space.md }}>Safety tip</AppText>
            <View style={styles.tip}>
              <Ionicons name="warning-outline" size={22} color="#B0623F" style={{ marginTop: 1 }} />
              <Text style={{ flex: 1, fontFamily: fonts.body, fontSize: 14.5, color: colors.ink, lineHeight: 21 }}>{asana.safety_tip}</Text>
            </View>
          </>
        )}
      </ScrollView>

      {/* bottom bar */}
      <View style={styles.bar}>
        {steps.length > 1 && <Button title="Back" variant="secondary" disabled={step === 0} onPress={() => setStep((s) => Math.max(0, s - 1))} style={{ paddingHorizontal: 26 }} />}
        <Button
          title={last || steps.length <= 1 ? 'Finish pose' : 'Next step'}
          loading={finishing}
          onPress={() => (last || steps.length <= 1 ? finish() : setStep((s) => s + 1))}
          style={{ flex: 1 }}
        />
      </View>

      <Notice
        visible={!!done}
        title="Pose complete"
        text={done ? `${done.minutes} min added to your practice.${done.badges.length ? ` You earned: ${done.badges.map((b) => b.name).join(', ')}.` : ''}` : ''}
        buttonLabel="Done"
        onClose={() => { setDone(null); back(); }}
      />
      <Notice visible={!!message} title="Something went wrong" text={message ?? ''} onClose={() => setMessage(null)} />
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  page: { flex: 1, backgroundColor: colors.cream },
  header: { flexDirection: 'row', alignItems: 'center', gap: 10, paddingHorizontal: space.xl, paddingTop: space.md, paddingBottom: space.sm },
  round: { width: 42, height: 42, borderRadius: 21, backgroundColor: colors.white, alignItems: 'center', justifyContent: 'center', ...shadow },
  sanskrit: { fontFamily: fonts.semi, fontStyle: 'italic', fontSize: 13, color: colors.ink, opacity: 0.65 },
  stage: { backgroundColor: colors.mist, borderRadius: 28, height: 250, alignItems: 'center', justifyContent: 'center', overflow: 'hidden' },
  halo: { position: 'absolute', width: 230, height: 230, borderRadius: 115, backgroundColor: 'rgba(255,255,255,0.5)' },
  stepPill: { position: 'absolute', top: 14, left: 14, backgroundColor: colors.forest, borderRadius: radius.pill, paddingHorizontal: 12, paddingVertical: 5 },
  info: { backgroundColor: colors.white, borderRadius: radius.pill, paddingHorizontal: 12, paddingVertical: 6 },
  cue: { flexDirection: 'row', alignItems: 'center', gap: 10, backgroundColor: colors.white, borderRadius: 16, padding: 12, paddingHorizontal: 14, marginTop: space.md },
  benefit: { backgroundColor: colors.sage, borderRadius: radius.pill, paddingHorizontal: 14, paddingVertical: 7 },
  tip: { flexDirection: 'row', gap: 12, backgroundColor: '#F5E3D8', borderRadius: 18, padding: 14 },
  bar: { position: 'absolute', left: 0, right: 0, bottom: 0, flexDirection: 'row', gap: 10, padding: space.xl, paddingBottom: space.xxl, backgroundColor: colors.cream },
});
