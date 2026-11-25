import { Ionicons } from '@expo/vector-icons';
import { Pressable, StyleSheet, Text, View } from 'react-native';

import type { Plan, Subscription } from '@/api';
import { dateOf } from '@/lib/format';
import { cadence, daysLeftLabel, formatMoney, perMonthLine, saveLabel, statusLabel } from '@/lib/plans';
import { colors, fonts, radius, shadow, space } from '@/theme';

import { AppText, Card } from './ui';

/** The green top of the screen: crown, title, and a curved cream edge. */
export function PlansHero({ title, subtitle, onBack }: { title: string; subtitle: string; onBack: () => void }) {
  return (
    <View style={styles.hero}>
      <View style={styles.circleBig} />
      <View style={styles.circleSmall} />
      <Pressable onPress={onBack} style={styles.back} accessibilityRole="button" accessibilityLabel="Back">
        <Ionicons name="chevron-back" size={24} color={colors.white} />
      </Pressable>
      <View style={styles.crown}><Text style={{ fontSize: 32 }}>👑</Text></View>
      <Text style={styles.heroTitle}>{title}</Text>
      <Text style={styles.heroText}>{subtitle}</Text>
      <View style={styles.curve} />
    </View>
  );
}

/** One plan card with a round selector. */
export function PlanCard({ plan, selected, onPress }: { plan: Plan; selected: boolean; onPress: () => void }) {
  const save = saveLabel(plan);
  return (
    <Pressable
      onPress={onPress}
      accessibilityRole="radio"
      accessibilityState={{ selected }}
      accessibilityLabel={`${plan.name}, ${formatMoney(plan.price, plan.currency)}${cadence(plan.months)}`}
      style={({ pressed }) => [styles.plan, selected && styles.planOn, pressed && { transform: [{ scale: 0.99 }] }]}
    >
      {plan.is_best_value && <View style={styles.ribbon}><Text style={styles.ribbonText}>BEST VALUE</Text></View>}
      <View style={[styles.radio, selected && styles.radioOn]}>{selected && <Ionicons name="checkmark" size={15} color={colors.white} />}</View>
      <View style={{ flex: 1 }}>
        <View style={{ flexDirection: 'row', alignItems: 'center', flexWrap: 'wrap', gap: 6 }}>
          <Text style={{ fontFamily: fonts.heading, fontSize: 17, color: colors.ink }}>{plan.name}</Text>
          {save && <View style={styles.save}><Text style={styles.saveText}>{save}</Text></View>}
        </View>
        <Text style={{ fontFamily: fonts.semi, fontSize: 13, color: colors.ink, opacity: 0.7, marginTop: 2 }}>{perMonthLine(plan)}</Text>
      </View>
      <View style={{ alignItems: 'flex-end' }}>
        <Text style={{ fontFamily: fonts.heading, fontSize: 20, color: colors.ink }}>{formatMoney(plan.price, plan.currency)}</Text>
        <Text style={{ fontFamily: fonts.semi, fontSize: 12.5, color: colors.ink, opacity: 0.6 }}>{cadence(plan.months)}</Text>
      </View>
    </Pressable>
  );
}

export interface CompareRow {
  feature: string;
  free: string | boolean;
  pro: string | boolean;
}

/** Free vs Pro table. A `true` shows a tick, a `false` a dash. */
export function CompareTable({ rows }: { rows: CompareRow[] }) {
  const cell = (v: string | boolean, pro: boolean) =>
    typeof v === 'boolean'
      ? <Ionicons name={v ? 'checkmark' : 'remove'} size={18} color={v ? colors.sage : colors.lock} />
      : <Text style={{ fontFamily: fonts.bold, fontSize: 13, color: pro ? colors.forest : colors.ink, textAlign: 'center' }}>{v}</Text>;
  return (
    <View style={styles.table}>
      <View style={[styles.tr, { backgroundColor: colors.mist }]}>
        <Text style={[styles.th, { flex: 1.25, textAlign: 'left' }]}>Feature</Text>
        <Text style={[styles.th, { flex: 1 }]}>Free</Text>
        <Text style={[styles.th, { flex: 1, color: '#9A6A1F' }]}>Pro</Text>
      </View>
      {rows.map((r, i) => (
        <View key={r.feature} style={[styles.tr, i < rows.length - 1 && { borderBottomWidth: 1, borderBottomColor: '#F0E8DB' }]}>
          <Text style={{ flex: 1.25, fontFamily: fonts.semi, fontSize: 14, color: colors.ink }}>{r.feature}</Text>
          <View style={{ flex: 1, alignItems: 'center' }}>{cell(r.free, false)}</View>
          <View style={{ flex: 1, alignItems: 'center', backgroundColor: '#FBF3E4', alignSelf: 'stretch', justifyContent: 'center' }}>{cell(r.pro, true)}</View>
        </View>
      ))}
    </View>
  );
}

/** Four small "why Pro" tiles. */
export function Perks() {
  const items: [string, string][] = [
    ['🧘', 'Every pose, step by step'],
    ['📹', 'Live classes and full videos'],
    ['🔥', 'Streaks and badges for all'],
    ['✨', 'New content as it arrives'],
  ];
  return (
    <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: 10 }}>
      {items.map(([icon, text]) => (
        <View key={text} style={styles.perk}>
          <View style={styles.perkIcon}><Text style={{ fontSize: 16 }}>{icon}</Text></View>
          <Text style={{ flex: 1, fontFamily: fonts.bold, fontSize: 13.5, color: colors.ink }}>{text}</Text>
        </View>
      ))}
    </View>
  );
}

const SOURCE: Record<Subscription['source'], string> = { trial: 'Free trial', payment: 'Paid', admin: 'Given by Praana' };

/** The member's running plan (for Pro members). */
export function CurrentPlan({ sub }: { sub: Subscription }) {
  const trialing = sub.status === 'trialing';
  const cancelled = sub.status === 'cancelled';
  return (
    <Card style={{ padding: space.lg }}>
      <View style={{ flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' }}>
        <AppText variant="heading" style={{ fontSize: 19 }}>Pro {sub.plan.name}</AppText>
        <View style={[styles.pill, { backgroundColor: cancelled ? colors.errorBg : trialing ? '#FBF3E4' : colors.mist }]}>
          <Text style={{ fontFamily: fonts.extra, fontSize: 11.5, color: cancelled ? colors.error : colors.forest }}>{statusLabel(sub.status).toUpperCase()}</Text>
        </View>
      </View>
      <Text style={{ fontFamily: fonts.heading, fontSize: 24, color: colors.forest, marginTop: 10 }}>{trialing && sub.trial_ends_at ? `Free trial: ${daysLeftLabel(sub.trial_ends_at)}` : daysLeftLabel(sub.current_period_end)}</Text>
      <View style={{ marginTop: 10, gap: 6 }}>
        <Line label="Started" value={dateOf(sub.started_at)} />
        {trialing && sub.trial_ends_at && <Line label="Free trial ends" value={dateOf(sub.trial_ends_at)} />}
        <Line label="Access until" value={dateOf(sub.current_period_end)} />
        <Line label="Renews" value={sub.auto_renews ? 'Yes' : 'No, it will not renew'} />
      </View>
    </Card>
  );
}

function Line({ label, value }: { label: string; value: string }) {
  return (
    <View style={{ flexDirection: 'row', justifyContent: 'space-between' }}>
      <Text style={{ fontFamily: fonts.semi, fontSize: 14, color: colors.ink, opacity: 0.65 }}>{label}</Text>
      <Text style={{ fontFamily: fonts.bold, fontSize: 14, color: colors.ink }}>{value}</Text>
    </View>
  );
}

/** Past and present plans, newest first. */
export function History({ subs }: { subs: Subscription[] }) {
  if (!subs.length) return null;
  return (
    <View style={styles.table}>
      {subs.map((s, i) => (
        <View key={s.id} style={[styles.historyRow, i < subs.length - 1 && { borderBottomWidth: 1, borderBottomColor: '#F0E8DB' }]}>
          <View style={{ flex: 1 }}>
            <Text style={{ fontFamily: fonts.bold, fontSize: 14.5, color: colors.ink }}>Pro {s.plan.name}</Text>
            <Text style={{ fontFamily: fonts.semi, fontSize: 12.5, color: colors.ink, opacity: 0.65 }}>
              {SOURCE[s.source]} · {dateOf(s.started_at)} to {dateOf(s.current_period_end)}
            </Text>
          </View>
          <Text style={{ fontFamily: fonts.extra, fontSize: 12, color: s.status === 'expired' ? colors.lock : colors.forest }}>{statusLabel(s.status)}</Text>
        </View>
      ))}
    </View>
  );
}

const styles = StyleSheet.create({
  hero: { backgroundColor: '#4E8272', paddingTop: 20, paddingBottom: 74, paddingHorizontal: 22, alignItems: 'center', overflow: 'hidden' },
  circleBig: { position: 'absolute', right: -60, top: -60, width: 200, height: 200, borderRadius: 100, backgroundColor: 'rgba(255,255,255,0.08)' },
  circleSmall: { position: 'absolute', left: -40, bottom: 20, width: 120, height: 120, borderRadius: 60, backgroundColor: 'rgba(255,255,255,0.06)' },
  back: { position: 'absolute', left: 18, top: 20, width: 40, height: 40, borderRadius: 20, backgroundColor: 'rgba(255,255,255,0.2)', alignItems: 'center', justifyContent: 'center', zIndex: 2 },
  crown: { width: 68, height: 68, borderRadius: 34, backgroundColor: colors.saffron, marginTop: 14, marginBottom: 12, alignItems: 'center', justifyContent: 'center', ...shadow },
  heroTitle: { fontFamily: fonts.heading, fontSize: 25, color: colors.white },
  heroText: { fontFamily: fonts.body, fontSize: 15, color: colors.white, opacity: 0.92, marginTop: 4, textAlign: 'center' },
  curve: { position: 'absolute', left: '-10%', width: '120%', bottom: -1, height: 54, backgroundColor: colors.cream, borderTopLeftRadius: 400, borderTopRightRadius: 400 },

  plan: { flexDirection: 'row', alignItems: 'center', gap: 14, backgroundColor: colors.white, borderWidth: 2.5, borderColor: 'transparent', borderRadius: radius.card, padding: 16, marginBottom: 12, ...shadow },
  planOn: { borderColor: colors.sage },
  radio: { width: 24, height: 24, borderRadius: 12, borderWidth: 2.5, borderColor: colors.blush, alignItems: 'center', justifyContent: 'center' },
  radioOn: { borderColor: colors.sage, backgroundColor: colors.sage },
  ribbon: { position: 'absolute', top: -11, right: 16, backgroundColor: colors.saffron, borderRadius: radius.pill, paddingHorizontal: 12, paddingVertical: 4, zIndex: 2 },
  ribbonText: { fontFamily: fonts.extra, fontSize: 11, color: colors.ink, letterSpacing: 0.4 },
  save: { backgroundColor: colors.mist, borderRadius: radius.pill, paddingHorizontal: 8, paddingVertical: 2 },
  saveText: { fontFamily: fonts.extra, fontSize: 11, color: colors.forest },

  table: { backgroundColor: colors.white, borderRadius: radius.card, overflow: 'hidden', ...shadow },
  tr: { flexDirection: 'row', alignItems: 'center', paddingLeft: 14, minHeight: 46 },
  th: { fontFamily: fonts.extra, fontSize: 12.5, color: colors.forest, textAlign: 'center', textTransform: 'uppercase', letterSpacing: 0.5, paddingVertical: 10 },
  perk: { flexBasis: '48%', flexGrow: 1, flexDirection: 'row', alignItems: 'center', gap: 10, backgroundColor: colors.white, borderRadius: 18, padding: 14, ...shadow },
  perkIcon: { width: 34, height: 34, borderRadius: 17, backgroundColor: colors.mist, alignItems: 'center', justifyContent: 'center' },
  pill: { borderRadius: radius.pill, paddingHorizontal: 10, paddingVertical: 4 },
  historyRow: { flexDirection: 'row', alignItems: 'center', gap: 10, padding: 14 },
});
