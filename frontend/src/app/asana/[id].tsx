import { Ionicons } from '@expo/vector-icons';
import { useLocalSearchParams, useRouter } from 'expo-router';
import { useCallback, useEffect, useMemo, useState } from 'react';
import { ActivityIndicator, Pressable, ScrollView, StyleSheet, Text, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import Svg, { Circle } from 'react-native-svg';

import { api, ApiError, type AsanaDetail, type BadgeBrief } from '@/api';
import { Notice, ProNotice } from '@/components/Notice';
import { PoseArt } from '@/components/PoseArt';
import { AppText, Badge, Button, ErrorState } from '@/components/ui';
import * as practice from '@/lib/practice';
import { colors, fonts, radius, shadow, space } from '@/theme';

type Mode = 'learn' | 'practice';
type Result = { minutes: number; badges: BadgeBrief[] };

const RING = 124;  // size of the countdown ring

/** The countdown: a ring that empties as the step runs, with the time in the middle. */
function Countdown({ seconds, fraction, paused }: { seconds: number; fraction: number; paused: boolean }) {
  const r = 42;
  const c = 2 * Math.PI * r;
  return (
    <View style={styles.ringWrap} accessible accessibilityRole="timer" accessibilityLabel={`${practice.clock(seconds)} left on this step${paused ? ', paused' : ''}`}>
      <Svg width={RING} height={RING} viewBox="0 0 100 100" style={{ transform: [{ rotate: '-90deg' }] }}>
        <Circle cx={50} cy={50} r={r} stroke={colors.blush} strokeWidth={8} fill="none" />
        <Circle cx={50} cy={50} r={r} stroke={paused ? '#B8B8B8' : colors.saffron} strokeWidth={8} fill="none" strokeLinecap="round"
          strokeDasharray={c} strokeDashoffset={c * (1 - fraction)} />
      </Svg>
      <Text style={[styles.ringText, paused && { color: '#8A8A8A' }]}>{practice.clock(seconds)}</Text>
    </View>
  );
}

export default function AsanaDetailScreen() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const router = useRouter();
  const [asana, setAsana] = useState<AsanaDetail | null>(null);
  const [error, setError] = useState<ApiError | null>(null);
  const [step, setStep] = useState(0);
  const [favorite, setFavorite] = useState(false);
  const [finishing, setFinishing] = useState(false);
  const [done, setDone] = useState<Result | null>(null);
  const [message, setMessage] = useState<string | null>(null);

  // timed Practice mode
  const [mode, setMode] = useState<Mode>('learn');
  const [run, setRun] = useState<practice.PracticeState>(practice.idle);
  const [result, setResult] = useState<Result | null>(null);
  const [saving, setSaving] = useState(false);
  const [saveFailed, setSaveFailed] = useState(false);
  const [saveTry, setSaveTry] = useState(0);

  const holds = useMemo(() => (asana ? asana.steps.map((s) => s.hold_seconds) : []), [asana]);

  const load = useCallback(async () => {
    setError(null);
    setAsana(null);
    try {
      const data = await api.asana(id);
      setAsana(data);
      setFavorite(data.is_favorite);
      setStep(0);
      setMode('learn');
      setRun(practice.idle);
    } catch (e) {
      setError(e instanceof ApiError ? e : new ApiError(0, 'Something went wrong. Please try again.'));
    }
  }, [id]);

  useEffect(() => {
    load();
  }, [load]);

  // one second at a time while a step is running (it stops by itself when paused, finished, or the screen closes)
  useEffect(() => {
    if (run.phase !== 'running') return;
    const timer = setInterval(() => setRun((r) => practice.tick(r, holds)), 1000);
    return () => clearInterval(timer);
  }, [run.phase, holds]);

  // when the last step ends, log the minutes that were really practised (once per run)
  useEffect(() => {
    if (run.phase !== 'finished' || !asana) return;
    const minutes = practice.minutesFor(run.elapsed);
    if (minutes < 1) {
      setResult({ minutes: 0, badges: [] });  // too short to count, so nothing is logged
      return;
    }
    let cancelled = false;
    setSaving(true);
    setSaveFailed(false);
    api.logPractice({ kind: 'asana', asana_id: asana.id, minutes })
      .then((res) => { if (!cancelled) setResult({ minutes: res.practice.minutes, badges: res.new_badges }); })
      .catch(() => { if (!cancelled) setSaveFailed(true); })
      .finally(() => { if (!cancelled) setSaving(false); });
    return () => { cancelled = true; };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [run.phase, saveTry]);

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

  function chooseMode(next: Mode) {
    setMode(next);
    setRun(practice.idle);  // changing mode always stops a running practice
    setResult(null);
    setSaveFailed(false);
  }

  function playAgain() {
    setResult(null);
    setSaveFailed(false);
    setRun(practice.start(holds));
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
  const practising = mode === 'practice' && run.phase !== 'idle';
  const shown = practising ? run.step : step;          // which step the picture and words are for
  const current = steps[shown];
  const last = step === steps.length - 1;
  const photo = current?.image ?? asana.cover_image;
  const totalSeconds = holds.reduce((a, b) => a + b, 0);
  const finished = mode === 'practice' && run.phase === 'finished';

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

      {/* Learn / Practice */}
      {steps.length > 0 && !finished && (
        <View style={styles.seg} accessibilityRole="tablist">
          {(['learn', 'practice'] as const).map((m) => (
            <Pressable key={m} onPress={() => chooseMode(m)} style={[styles.segItem, mode === m && styles.segOn]} accessibilityRole="tab" accessibilityState={{ selected: mode === m }}>
              <Text style={{ fontFamily: fonts.bold, fontSize: 13.5, color: mode === m ? colors.forest : colors.ink, opacity: mode === m ? 1 : 0.6 }}>{m === 'learn' ? 'Learn' : 'Practice'}</Text>
            </Pressable>
          ))}
        </View>
      )}

      {finished ? (
        // ---- finished: well done, play again
        <View style={styles.finished}>
          <View style={styles.checkCircle}><Ionicons name="checkmark" size={46} color={colors.white} /></View>
          <AppText variant="title" style={{ fontSize: 26, marginTop: space.lg }}>Well done</AppText>
          <AppText style={{ textAlign: 'center', marginTop: 6 }}>{asana.name} complete</AppText>
          {saving ? (
            <ActivityIndicator style={{ marginTop: space.md }} color={colors.sage} />
          ) : saveFailed ? (
            <>
              <AppText variant="small" style={{ textAlign: 'center', marginTop: space.md, color: '#C4553F', opacity: 1 }}>We could not save your practice.</AppText>
              <Button title="Try saving again" variant="secondary" onPress={() => setSaveTry((n) => n + 1)} style={{ marginTop: space.sm }} />
            </>
          ) : result ? (
            <>
              <AppText style={{ textAlign: 'center', marginTop: 4 }}>
                {result.minutes > 0 ? `You practised ${result.minutes} min` : 'That was quick, so no minutes were added this time'}
              </AppText>
              {result.badges.length > 0 && <AppText style={{ textAlign: 'center', marginTop: 8, fontFamily: fonts.bold, color: colors.forest }}>You earned: {result.badges.map((b) => b.name).join(', ')}</AppText>}
            </>
          ) : null}
        </View>
      ) : (
        <ScrollView contentContainerStyle={{ padding: space.xl, paddingBottom: 120 }} showsVerticalScrollIndicator={false}>
          {/* the picture: a photo fills the frame, the outline figure sits in the middle */}
          <View style={[styles.stage, !!photo && { height: 320 }, practising && { height: 190 }]}>
            {!photo && <View style={styles.halo} />}
            <PoseArt name={asana.name} size={200} step={steps.length ? shown : undefined} imageUri={photo} fill={!!photo} />
            {steps.length > 0 && (
              <View style={styles.stepPill}><Text style={{ fontFamily: fonts.bold, color: colors.white, fontSize: 12 }}>Step {shown + 1} of {steps.length}</Text></View>
            )}
          </View>

          {!practising && (
            <View style={{ flexDirection: 'row', gap: 8, flexWrap: 'wrap', marginTop: space.md }}>
              {[asana.level_label, asana.duration_text, `${steps.length} ${steps.length === 1 ? 'step' : 'steps'}`].map((t) => (
                <View key={t} style={styles.info}><Text style={{ fontFamily: fonts.extra, fontSize: 12.5, color: colors.forest }}>{t}</Text></View>
              ))}
            </View>
          )}

          {steps.length > 0 && current && (
            <>
              <View style={{ flexDirection: 'row', gap: 6, marginTop: space.lg }}>
                {steps.map((s, i) => (
                  <Pressable key={s.step_no} disabled={practising} onPress={() => setStep(i)} hitSlop={{ top: 10, bottom: 10 }} style={{ flex: 1 }} accessibilityRole="button" accessibilityLabel={`Go to step ${i + 1}`}>
                    <View style={{ height: 6, borderRadius: 4, backgroundColor: i < shown ? colors.sage : i === shown ? colors.saffron : colors.blush }} />
                  </Pressable>
                ))}
              </View>
              <AppText variant="heading" style={{ marginTop: space.lg, marginBottom: 4, textAlign: practising ? 'center' : 'left' }}>{shown + 1}. {current.title}</AppText>

              {practising && <Countdown seconds={run.remaining} fraction={practice.fractionLeft(run, holds)} paused={run.phase === 'paused'} />}
              {practising && <AppText variant="small" style={{ textAlign: 'center', marginBottom: space.sm }}>{run.phase === 'paused' ? 'Paused' : 'Moves on by itself'}</AppText>}

              <AppText style={{ opacity: 0.88 }}>{current.instruction}</AppText>
              {!!current.breathing_cue && (
                <View style={styles.cue}>
                  <Ionicons name="leaf-outline" size={20} color={colors.sage} />
                  <Text style={{ fontFamily: fonts.extra, fontSize: 14, color: colors.forest, flex: 1 }}>{current.breathing_cue}</Text>
                </View>
              )}
              {mode === 'practice' && run.phase === 'idle' && (
                <View style={styles.cue}>
                  <Ionicons name="timer-outline" size={20} color={colors.sage} />
                  <Text style={{ fontFamily: fonts.extra, fontSize: 14, color: colors.forest, flex: 1 }}>
                    Each step is timed and moves on by itself, about {practice.clock(totalSeconds)} in all. Place your phone where you can see it, then tap Start.
                  </Text>
                </View>
              )}
            </>
          )}

          {!practising && asana.benefits.length > 0 && (
            <>
              <AppText variant="heading" style={{ fontSize: 16, marginTop: space.xxl, marginBottom: space.md }}>Benefits</AppText>
              <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: 8 }}>
                {asana.benefits.map((b) => (
                  <View key={b} style={styles.benefit}><Text style={{ fontFamily: fonts.extra, fontSize: 13, color: colors.white }}>{b}</Text></View>
                ))}
              </View>
            </>
          )}

          {!practising && !!asana.safety_tip && (
            <>
              <AppText variant="heading" style={{ fontSize: 16, marginTop: space.xxl, marginBottom: space.md }}>Safety tip</AppText>
              <View style={styles.tip}>
                <Ionicons name="warning-outline" size={22} color="#B0623F" style={{ marginTop: 1 }} />
                <Text style={{ flex: 1, fontFamily: fonts.body, fontSize: 14.5, color: colors.ink, lineHeight: 21 }}>{asana.safety_tip}</Text>
              </View>
            </>
          )}
        </ScrollView>
      )}

      {/* bottom bar */}
      <View style={styles.bar}>
        {mode === 'learn' && (
          <>
            {steps.length > 1 && <Button title="Back" variant="secondary" disabled={step === 0} onPress={() => setStep((s) => Math.max(0, s - 1))} style={{ paddingHorizontal: 26 }} />}
            <Button
              title={last || steps.length <= 1 ? 'Finish pose' : 'Next step'}
              loading={finishing}
              onPress={() => (last || steps.length <= 1 ? finish() : setStep((s) => s + 1))}
              style={{ flex: 1 }}
            />
          </>
        )}
        {mode === 'practice' && run.phase === 'idle' && <Button title="Start" onPress={() => setRun(practice.start(holds))} style={{ flex: 1 }} />}
        {mode === 'practice' && run.phase === 'running' && (
          <>
            <Button title="Pause" variant="secondary" onPress={() => setRun(practice.pause)} style={{ flex: 1 }} />
            <Button title="Skip" variant="secondary" onPress={() => setRun((r) => practice.skip(r, holds))} style={{ flex: 1 }} />
          </>
        )}
        {mode === 'practice' && run.phase === 'paused' && (
          <>
            <Button title="Resume" onPress={() => setRun(practice.resume)} style={{ flex: 1 }} />
            <Button title="Stop" variant="secondary" onPress={() => chooseMode('practice')} style={{ flex: 1 }} />
          </>
        )}
        {mode === 'practice' && run.phase === 'finished' && (
          <>
            <Button title="Done" variant="secondary" onPress={back} style={{ flex: 1 }} />
            <Button title="Play again" onPress={playAgain} disabled={saving} style={{ flex: 2 }} />
          </>
        )}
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
  seg: { flexDirection: 'row', marginHorizontal: space.xl, marginBottom: space.xs, backgroundColor: '#E9E0D0', borderRadius: radius.pill, padding: 3 },
  segItem: { flex: 1, alignItems: 'center', paddingVertical: 8, borderRadius: radius.pill },
  segOn: { backgroundColor: colors.white },
  stage: { backgroundColor: colors.mist, borderRadius: 28, height: 250, alignItems: 'center', justifyContent: 'center', overflow: 'hidden' },
  halo: { position: 'absolute', width: 230, height: 230, borderRadius: 115, backgroundColor: 'rgba(255,255,255,0.5)' },
  stepPill: { position: 'absolute', top: 14, left: 14, backgroundColor: colors.forest, borderRadius: radius.pill, paddingHorizontal: 12, paddingVertical: 5 },
  info: { backgroundColor: colors.white, borderRadius: radius.pill, paddingHorizontal: 12, paddingVertical: 6 },
  cue: { flexDirection: 'row', alignItems: 'center', gap: 10, backgroundColor: colors.white, borderRadius: 16, padding: 12, paddingHorizontal: 14, marginTop: space.md },
  benefit: { backgroundColor: colors.sage, borderRadius: radius.pill, paddingHorizontal: 14, paddingVertical: 7 },
  tip: { flexDirection: 'row', gap: 12, backgroundColor: '#F5E3D8', borderRadius: 18, padding: 14 },
  ringWrap: { alignSelf: 'center', width: RING, height: RING, alignItems: 'center', justifyContent: 'center', marginVertical: space.sm },
  ringText: { position: 'absolute', fontFamily: fonts.heading, fontSize: 30, color: colors.ink },
  finished: { flex: 1, alignItems: 'center', justifyContent: 'center', paddingHorizontal: space.xl, paddingBottom: 120 },
  checkCircle: { width: 88, height: 88, borderRadius: 44, backgroundColor: colors.sage, alignItems: 'center', justifyContent: 'center' },
  bar: { position: 'absolute', left: 0, right: 0, bottom: 0, flexDirection: 'row', gap: 10, padding: space.xl, paddingBottom: space.xxl, backgroundColor: colors.cream },
});
