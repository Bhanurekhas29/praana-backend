import { useFocusEffect } from 'expo-router';
import { useCallback, useMemo, useRef, useState } from 'react';
import { ActivityIndicator, Pressable, RefreshControl, ScrollView, StyleSheet, Text, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

import { api, ApiError, type LiveWeek } from '@/api';
import { ClassRow, LiveNowCard } from '@/components/live';
import { ProNotice } from '@/components/Notice';
import { AppText, Button } from '@/components/ui';
import { groupByDay, istToday, weekStrip } from '@/lib/format';
import { colors, fonts, radius, shadow, space } from '@/theme';

const REFRESH_EVERY_MS = 60_000; // so "Join" turns on by itself when a class is about to start

export default function Live() {
  const [week, setWeek] = useState<LiveWeek | null>(null);
  const [selected, setSelected] = useState(0);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [pro, setPro] = useState(false);
  const busy = useRef(false);

  const load = useCallback(async (mode: 'first' | 'pull' | 'quiet') => {
    if (busy.current) return;
    busy.current = true;
    if (mode === 'first') setLoading(true);
    if (mode === 'pull') setRefreshing(true);
    try {
      setWeek(await api.liveClasses());
      setError(null);
    } catch (e) {
      if (mode !== 'quiet') setError(e instanceof ApiError ? e.message : 'Something went wrong. Please try again.'); // a quiet refresh never shows an error
    } finally {
      busy.current = false;
      setLoading(false);
      setRefreshing(false);
    }
  }, []);

  // load when the tab opens, then refresh every minute while it is showing
  useFocusEffect(
    useCallback(() => {
      load(week ? 'quiet' : 'first');
      const timer = setInterval(() => load('quiet'), REFRESH_EVERY_MS);
      return () => clearInterval(timer);
      // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [load]),
  );

  const days = useMemo(() => weekStrip(week?.meta.from ?? istToday()), [week?.meta.from]);
  const byDay = useMemo(() => groupByDay(week?.data ?? []), [week]);
  const day = days[Math.min(selected, days.length - 1)];
  const classes = byDay[day.date] ?? [];
  const liveNow = classes.filter((c) => c.status === 'live');
  const rest = classes.filter((c) => c.status !== 'live');

  return (
    <SafeAreaView edges={['top']} style={{ flex: 1, backgroundColor: colors.cream }}>
      <View style={{ paddingHorizontal: space.xl, paddingTop: space.lg, flexDirection: 'row', justifyContent: 'space-between', alignItems: 'flex-end' }}>
        <View style={{ flex: 1 }}>
          <AppText variant="title">Live classes</AppText>
          <AppText variant="small" style={{ marginTop: 2, fontSize: 14 }}>Join on Zoom with your teacher</AppText>
        </View>
        <View style={styles.tz}><Text style={{ fontFamily: fonts.extra, fontSize: 12, color: colors.forest }}>IST</Text></View>
      </View>

      {/* the 7 day buttons */}
      <View style={styles.strip}>
        {days.map((d, i) => {
          const on = i === selected;
          const has = (byDay[d.date]?.length ?? 0) > 0;
          return (
            <Pressable key={d.date} onPress={() => setSelected(i)} accessibilityRole="button" accessibilityState={{ selected: on }}
              accessibilityLabel={`${i === 0 ? 'Today' : d.weekday} ${d.number}${has ? ', has classes' : ''}`}
              style={[styles.day, on && { backgroundColor: colors.sage }]}>
              <Text style={[styles.dayName, on && { color: colors.white, opacity: 1 }]}>{i === 0 ? 'Today' : d.weekday}</Text>
              <Text style={[styles.dayNumber, on && { color: colors.white }]}>{d.number}</Text>
              <View style={[styles.dayDot, { opacity: has ? 1 : 0 }, on && { backgroundColor: colors.white }]} />
            </Pressable>
          );
        })}
      </View>

      {loading && !week ? (
        <View style={styles.center}><ActivityIndicator size="large" color={colors.sage} /></View>
      ) : error && !week ? (
        <View style={styles.center}>
          <AppText variant="heading" style={{ textAlign: 'center' }}>Could not load the classes</AppText>
          <AppText style={{ textAlign: 'center', opacity: 0.7, marginVertical: space.md }}>{error}</AppText>
          <Button title="Try again" onPress={() => load('first')} style={{ alignSelf: 'stretch' }} />
        </View>
      ) : (
        <ScrollView
          contentContainerStyle={{ padding: space.xl, paddingTop: space.md, flexGrow: 1 }}
          showsVerticalScrollIndicator={false}
          refreshControl={<RefreshControl refreshing={refreshing} onRefresh={() => load('pull')} tintColor={colors.sage} />}
        >
          {classes.length === 0 ? (
            <View style={styles.rest}>
              <View style={styles.restIcon}><Text style={{ fontSize: 30 }}>🌿</Text></View>
              <AppText variant="heading" style={{ fontSize: 17 }}>Rest day</AppText>
              <AppText style={{ opacity: 0.7, textAlign: 'center', marginTop: 6, maxWidth: 280 }}>No live classes on this day. Try another day or watch a video.</AppText>
            </View>
          ) : (
            <>
              {liveNow.map((c) => <LiveNowCard key={c.id} item={c} onLocked={() => setPro(true)} />)}
              {rest.length > 0 && (
                <View style={{ flexDirection: 'row', justifyContent: 'space-between', alignItems: 'baseline', marginTop: liveNow.length ? space.md : 0, marginBottom: space.md }}>
                  <AppText variant="heading" style={{ fontSize: 18 }}>{selected === 0 && liveNow.length ? 'Later today' : 'Classes'}</AppText>
                  <AppText variant="small">{rest.length} {rest.length === 1 ? 'class' : 'classes'}</AppText>
                </View>
              )}
              {rest.map((c) => <ClassRow key={c.id} item={c} onLocked={() => setPro(true)} />)}
            </>
          )}
        </ScrollView>
      )}

      <ProNotice visible={pro} title="Pro live class" text="Upgrade to join every live class and watch the recordings." buttonLabel="Maybe later" onClose={() => setPro(false)} />
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  tz: { backgroundColor: colors.white, borderRadius: radius.pill, paddingHorizontal: 12, paddingVertical: 6, ...shadow },
  strip: { flexDirection: 'row', gap: 6, paddingHorizontal: space.xl, paddingTop: space.lg, paddingBottom: 6 },
  day: { flex: 1, backgroundColor: colors.white, borderRadius: 18, paddingVertical: 10, alignItems: 'center', ...shadow },
  dayName: { fontFamily: fonts.extra, fontSize: 11, color: colors.ink, opacity: 0.6 },
  dayNumber: { fontFamily: fonts.heading, fontSize: 18, color: colors.ink, marginTop: 2 },
  dayDot: { width: 6, height: 6, borderRadius: 3, backgroundColor: colors.saffron, marginTop: 5 },
  center: { flex: 1, alignItems: 'center', justifyContent: 'center', padding: space.xxl },
  rest: { alignItems: 'center', justifyContent: 'center', paddingVertical: 56 },
  restIcon: { width: 74, height: 74, borderRadius: 37, backgroundColor: colors.mist, alignItems: 'center', justifyContent: 'center', marginBottom: 12 },
});
