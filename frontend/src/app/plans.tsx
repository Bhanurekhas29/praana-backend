import { Ionicons } from '@expo/vector-icons';
import { useRouter } from 'expo-router';
import { useCallback, useEffect, useState } from 'react';
import { Modal, Pressable, ScrollView, StyleSheet, Text, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

import { api, ApiError, type Plan, type Subscription } from '@/api';
import { useAuth } from '@/auth/AuthContext';
import { Notice } from '@/components/Notice';
import { CompareTable, CurrentPlan, History, Perks, PlanCard, PlansHero, type CompareRow } from '@/components/plans';
import { AppText, Button, ErrorBanner, ErrorState, Loading } from '@/components/ui';
import { dateOf } from '@/lib/format';
import {
  confirmLabel, ctaLabel, defaultPlan, dueToday, formatMoney, planErrorMessage, summaryLine, trialNote,
} from '@/lib/plans';
import { colors, fonts, radius, space } from '@/theme';

type Method = 'upi' | 'card' | 'net';
const METHODS: { id: Method; tag: string; label: string }[] = [
  { id: 'upi', tag: 'UPI', label: 'UPI' },
  { id: 'card', tag: 'CARD', label: 'Credit or debit card' },
  { id: 'net', tag: 'NET', label: 'Net banking' },
];

export default function Plans() {
  const router = useRouter();
  const { user, setMember, refreshUser } = useAuth();
  const isPro = user?.plan === 'pro';

  const [plans, setPlans] = useState<Plan[]>([]);
  const [trialAvailable, setTrialAvailable] = useState(false);
  const [counts, setCounts] = useState<{ asanas: { total: number; free: number } | null; videos: { total: number; free: number } | null }>({ asanas: null, videos: null });
  const [current, setCurrent] = useState<Subscription | null>(null);
  const [history, setHistory] = useState<Subscription[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [selected, setSelected] = useState<number | null>(null);
  const [sheet, setSheet] = useState(false);
  const [method, setMethod] = useState<Method>('upi');
  const [busy, setBusy] = useState(false);
  const [sheetError, setSheetError] = useState<string | null>(null);
  const [done, setDone] = useState(false);

  const [askCancel, setAskCancel] = useState(false);
  const [cancelBusy, setCancelBusy] = useState(false);
  const [cancelError, setCancelError] = useState<string | null>(null);

  const back = () => (router.canGoBack() ? router.back() : router.replace('/'));

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      if (isPro) {
        const [cur, all] = await Promise.all([api.currentSubscription(), api.subscriptions()]);
        setCurrent(cur.data);
        setHistory(all.data);
      } else {
        const res = await api.plans();
        setPlans(res.data);
        setTrialAvailable(res.meta.trial_available);
        setSelected((old) => old ?? defaultPlan(res.data)?.id ?? null);
        // the Free vs Pro numbers are nice to have; the screen works without them
        Promise.all([api.asanas({ limit: 1 }), api.videos({ limit: 1 })])
          .then(([a, v]) => setCounts({ asanas: { total: a.meta.total, free: a.meta.free }, videos: { total: v.meta.total, free: v.meta.free } }))
          .catch(() => undefined);
      }
    } catch (e) {
      setError(e instanceof ApiError ? planErrorMessage(e.code, e.message) : 'Something went wrong. Please try again.');
    } finally {
      setLoading(false);
    }
  }, [isPro]);

  useEffect(() => {
    if (user && !done) load();
  }, [user?.id, isPro, done]); // eslint-disable-line react-hooks/exhaustive-deps

  const plan = plans.find((p) => p.id === selected) ?? null;

  async function confirm() {
    if (!plan || busy) return; // a second tap while the first is running does nothing
    setBusy(true);
    setSheetError(null);
    try {
      const res = await api.subscribe(plan.code);
      setMember(res.user);
      setSheet(false);
      setDone(true);
    } catch (e) {
      const code = e instanceof ApiError ? e.code : undefined;
      setSheetError(planErrorMessage(code, e instanceof ApiError ? e.message : ''));
      if (code === 'already_subscribed') refreshUser().catch(() => undefined); // the screen then switches to Manage plan
    } finally {
      setBusy(false);
    }
  }

  async function cancelPlan() {
    setCancelBusy(true);
    setCancelError(null);
    try {
      const res = await api.cancelSubscription();
      setMember(res.user);
      setCurrent(res.subscription);
      setHistory((old) => old.map((s) => (s.id === res.subscription.id ? res.subscription : s)));
      setAskCancel(false);
    } catch (e) {
      setAskCancel(false);
      setCancelError(planErrorMessage(e instanceof ApiError ? e.code : undefined, e instanceof ApiError ? e.message : ''));
    } finally {
      setCancelBusy(false);
    }
  }

  if (!user) return null;
  if (done) return <Success plan={plan} trial={trialAvailable} onGo={() => router.replace('/')} />;
  if (loading && !plans.length && !current) return <Loading />;
  if (error && !plans.length && !current && !history.length) return <ErrorState message={error} onRetry={load} />;

  // ------------------------------------------------------------ a Pro member: manage the plan
  if (isPro) {
    return (
      <SafeAreaView edges={['top']} style={{ flex: 1, backgroundColor: '#4E8272' }}>
        <View style={{ flex: 1, backgroundColor: colors.cream }}>
          <ScrollView showsVerticalScrollIndicator={false} contentContainerStyle={{ paddingBottom: 40 }}>
            <PlansHero title="Your Praana Pro" subtitle="Everything is unlocked. Enjoy your practice." onBack={back} />
            <View style={{ paddingHorizontal: space.xl, marginTop: -34 }}>
              {current ? <CurrentPlan sub={current} /> : (
                <AppText style={{ textAlign: 'center', opacity: 0.7 }}>Pro access is on for your account.</AppText>
              )}
              <ErrorBanner message={cancelError} />
              {current?.auto_renews ? (
                <Button title="Cancel plan" variant="secondary" onPress={() => setAskCancel(true)} style={{ marginTop: space.lg }} />
              ) : current ? (
                <AppText variant="small" style={{ textAlign: 'center', marginTop: space.lg }}>
                  Your plan will not renew. Pro stays on until {dateOf(current.current_period_end)}, then your account goes back to Free.
                </AppText>
              ) : null}

              {history.length > 0 && <AppText variant="heading" style={{ marginTop: space.xxl, marginBottom: space.md }}>Your plans</AppText>}
              <History subs={history} />
            </View>
          </ScrollView>
        </View>
        <Notice
          visible={askCancel}
          title="Cancel your plan?"
          text={`You keep Pro until ${current ? dateOf(current.current_period_end) : 'the end of the period'}. After that your account goes back to Free.`}
          secondLabel={cancelBusy ? 'Cancelling...' : 'Yes, cancel plan'}
          onSecond={cancelPlan}
          buttonLabel="Keep my plan"
          onClose={() => setAskCancel(false)}
        />
      </SafeAreaView>
    );
  }

  // ------------------------------------------------------------ a Free member: choose a plan
  const rows: CompareRow[] = [
    { feature: 'Asanas with steps', free: counts.asanas ? `${counts.asanas.free} poses` : 'Some poses', pro: counts.asanas ? `All ${counts.asanas.total}` : 'All poses' },
    { feature: 'Video library', free: counts.videos ? `${counts.videos.free} videos` : 'Some videos', pro: counts.videos ? `All ${counts.videos.total}` : 'Full library' },
    { feature: 'Live classes', free: 'Some classes', pro: 'All classes' },
    { feature: 'Streaks and badges', free: true, pro: true },
    { feature: 'Gallery', free: true, pro: true },
  ];

  return (
    <SafeAreaView edges={['top']} style={{ flex: 1, backgroundColor: '#4E8272' }}>
      <View style={{ flex: 1, backgroundColor: colors.cream }}>
        <ScrollView showsVerticalScrollIndicator={false} contentContainerStyle={{ paddingBottom: 190 }}>
          <PlansHero title="Go Praana Pro" subtitle="Everything unlocked. Practice your way." onBack={back} />

          <View style={{ paddingHorizontal: space.xl, marginTop: -34 }}>
            {plans.map((p) => <PlanCard key={p.id} plan={p} selected={p.id === selected} onPress={() => setSelected(p.id)} />)}
            <Text style={styles.note}>{trialNote(plans, trialAvailable)}</Text>

            <AppText variant="heading" style={{ fontSize: 19, marginTop: space.xxl, marginBottom: space.md }}>Free vs Pro</AppText>
            <CompareTable rows={rows} />

            <AppText variant="heading" style={{ fontSize: 19, marginTop: space.xxl, marginBottom: space.md }}>Why members love Pro</AppText>
            <Perks />

            <Text style={styles.fine}>Prices shown are sample prices for this demo. Payment is simulated, and no money is charged.</Text>
          </View>
        </ScrollView>

        <View style={styles.cta}>
          <Button title={plan ? ctaLabel(plan, trialAvailable) : 'Choose a plan'} onPress={() => { setSheetError(null); setSheet(true); }} disabled={!plan} />
          <Pressable onPress={back} accessibilityRole="button" style={{ alignSelf: 'center', paddingVertical: 12 }}>
            <Text style={{ fontFamily: fonts.bold, fontSize: 14, color: colors.forest }}>Continue with Free</Text>
          </Pressable>
        </View>
      </View>

      {/* the confirm sheet */}
      <Modal visible={sheet && !!plan} transparent animationType="slide" onRequestClose={() => { if (!busy) setSheet(false); }}>
        <Pressable style={styles.shade} onPress={() => !busy && setSheet(false)}>
          <Pressable style={styles.sheet} onPress={() => undefined}>
            <View style={styles.grab} />
            <AppText variant="heading" style={{ fontSize: 20 }}>Confirm your upgrade</AppText>
            {plan && (
              <View style={styles.sum}>
                <View style={{ flex: 1 }}>
                  <Text style={{ fontFamily: fonts.heading, fontSize: 15, color: colors.ink }}>Pro {plan.name}</Text>
                  <Text style={{ fontFamily: fonts.semi, fontSize: 13, color: colors.ink, opacity: 0.65 }}>{summaryLine(plan, trialAvailable)}</Text>
                </View>
                <View style={{ alignItems: 'flex-end' }}>
                  <Text style={{ fontFamily: fonts.heading, fontSize: 20, color: colors.ink }}>{dueToday(plan, trialAvailable)}</Text>
                  <Text style={{ fontFamily: fonts.semi, fontSize: 11.5, color: colors.ink, opacity: 0.6 }}>due today</Text>
                </View>
              </View>
            )}

            {METHODS.map((m) => {
              const on = method === m.id;
              return (
                <Pressable key={m.id} onPress={() => setMethod(m.id)} accessibilityRole="radio" accessibilityState={{ selected: on }} style={[styles.method, on && { borderColor: colors.sage }]}>
                  <View style={styles.methodTag}><Text style={{ fontFamily: fonts.extra, fontSize: 11, color: colors.forest }}>{m.tag}</Text></View>
                  <Text style={{ flex: 1, fontFamily: fonts.bold, fontSize: 15, color: colors.ink }}>{m.label}</Text>
                  <View style={[styles.radio, on && { borderColor: colors.sage, backgroundColor: colors.sage }]}>{on && <Ionicons name="checkmark" size={14} color={colors.white} />}</View>
                </Pressable>
              );
            })}

            <Text style={styles.demo}>Demo only · no real payment</Text>
            <ErrorBanner message={sheetError} />
            <Button title={plan ? confirmLabel(plan, trialAvailable) : 'Confirm'} onPress={confirm} loading={busy} />
          </Pressable>
        </Pressable>
      </Modal>
    </SafeAreaView>
  );
}

function Success({ plan, trial, onGo }: { plan: Plan | null; trial: boolean; onGo: () => void }) {
  const text = trial && plan && plan.trial_days > 0
    ? `Your ${plan.trial_days}-day free trial has started. Everything in Praana is now unlocked.`
    : plan ? `Your ${formatMoney(plan.price, plan.currency)} plan is active. Everything in Praana is now unlocked.` : 'Everything in Praana is now unlocked.';
  return (
    <SafeAreaView style={{ flex: 1, backgroundColor: '#3F7265' }}>
      <View style={styles.doneBox}>
        <Text style={[styles.spark, { left: '14%', top: '16%' }]}>✦</Text>
        <Text style={[styles.spark, { right: '12%', top: '24%' }]}>✦</Text>
        <Text style={[styles.spark, { left: '20%', bottom: '22%' }]}>✦</Text>
        <Text style={[styles.spark, { right: '18%', bottom: '28%' }]}>✦</Text>
        <View style={styles.ring}><Text style={{ fontSize: 52 }}>👑</Text></View>
        <Text style={{ fontFamily: fonts.heading, fontSize: 28, color: colors.white, marginTop: 36 }}>You are Pro!</Text>
        <Text style={{ fontFamily: fonts.body, fontSize: 16, color: colors.white, opacity: 0.92, textAlign: 'center', marginTop: 8, marginBottom: 22, maxWidth: 300, lineHeight: 23 }}>{text}</Text>
        <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: 8, justifyContent: 'center', marginBottom: 26 }}>
          {['All asanas', 'Live classes', 'Full videos'].map((c) => (
            <View key={c} style={styles.chip}><Text style={{ fontFamily: fonts.extra, fontSize: 13, color: colors.white }}>{c}</Text></View>
          ))}
        </View>
        <Pressable onPress={onGo} accessibilityRole="button" style={styles.goBtn}>
          <Text style={{ fontFamily: fonts.heading, fontSize: 17, color: colors.forest }}>Start exploring</Text>
        </Pressable>
      </View>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  note: { textAlign: 'center', fontFamily: fonts.bold, fontSize: 13, color: colors.ink, opacity: 0.7, marginTop: 2 },
  fine: { textAlign: 'center', fontFamily: fonts.body, fontSize: 12, color: colors.ink, opacity: 0.6, marginTop: space.xl, lineHeight: 18 },
  cta: { position: 'absolute', left: 0, right: 0, bottom: 0, backgroundColor: colors.cream, paddingHorizontal: space.xl, paddingTop: 14, paddingBottom: 10, borderTopWidth: 1, borderTopColor: '#EFE6D6' },
  shade: { flex: 1, backgroundColor: 'rgba(31,58,61,0.5)', justifyContent: 'flex-end' },
  sheet: { backgroundColor: colors.cream, borderTopLeftRadius: 28, borderTopRightRadius: 28, padding: 22, paddingTop: 14, paddingBottom: 26, width: '100%', maxWidth: 480, alignSelf: 'center' },
  grab: { width: 44, height: 5, borderRadius: 3, backgroundColor: colors.blush, alignSelf: 'center', marginBottom: 14 },
  sum: { flexDirection: 'row', alignItems: 'center', gap: 10, backgroundColor: colors.white, borderRadius: 18, padding: 14, marginVertical: 14 },
  method: { flexDirection: 'row', alignItems: 'center', gap: 12, backgroundColor: colors.white, borderWidth: 2, borderColor: 'transparent', borderRadius: 16, padding: 12, marginBottom: 8 },
  methodTag: { minWidth: 40, height: 36, paddingHorizontal: 6, borderRadius: 10, backgroundColor: colors.mist, alignItems: 'center', justifyContent: 'center' },
  radio: { width: 22, height: 22, borderRadius: 11, borderWidth: 2.5, borderColor: colors.blush, alignItems: 'center', justifyContent: 'center' },
  demo: { textAlign: 'center', fontFamily: fonts.bold, fontSize: 12, color: colors.ink, opacity: 0.6, marginVertical: 10 },
  doneBox: { flex: 1, alignItems: 'center', justifyContent: 'center', padding: 30 },
  ring: { width: 110, height: 110, borderRadius: 55, backgroundColor: colors.saffron, alignItems: 'center', justifyContent: 'center', borderWidth: 14, borderColor: 'rgba(255,255,255,0.14)' },
  spark: { position: 'absolute', color: '#F3C677', fontSize: 22 },
  chip: { backgroundColor: 'rgba(255,255,255,0.15)', borderRadius: radius.pill, paddingHorizontal: 12, paddingVertical: 6 },
  goBtn: { backgroundColor: colors.white, borderRadius: radius.pill, paddingVertical: 16, alignItems: 'center', alignSelf: 'center', maxWidth: 300, width: '100%' },
});
