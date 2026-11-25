import { Ionicons } from '@expo/vector-icons';
import type { ComponentProps } from 'react';
import { Pressable, ScrollView, StyleSheet, Switch, Text, View } from 'react-native';

import type { BadgeItem, Stats, User } from '@/api';
import { barHeight, badgeEmoji, compactNumber, initial, planBadgeText } from '@/lib/profile';
import { dateOf } from '@/lib/format';
import { colors, fonts, radius, shadow, space } from '@/theme';

import { AppText, Card } from './ui';

type IconName = ComponentProps<typeof Ionicons>['name'];

/** Green top of the Profile: avatar, name, email, plan badge, and the Edit button. */
export function ProfileHero({ user, onEdit }: { user: User; onEdit: () => void }) {
  const pro = user.plan === 'pro';
  return (
    <View style={styles.hero}>
      <View style={styles.circle} />
      <Pressable onPress={onEdit} style={styles.edit} accessibilityRole="button" accessibilityLabel="Edit profile">
        <Text style={{ fontFamily: fonts.bold, fontSize: 13, color: colors.white }}>Edit</Text>
      </Pressable>
      <View style={styles.avatar}><Text style={{ fontFamily: fonts.heading, fontSize: 34, color: colors.forest }}>{initial(user.name, user.email)}</Text></View>
      <Text style={{ fontFamily: fonts.heading, fontSize: 22, color: colors.white }}>{user.name}</Text>
      <Text style={{ fontFamily: fonts.body, fontSize: 14, color: colors.white, opacity: 0.85, marginTop: 2, marginBottom: 8 }}>{user.email}</Text>
      <View style={[styles.plan, { backgroundColor: pro ? colors.saffron : colors.mist }]}>
        <Text style={{ fontFamily: fonts.extra, fontSize: 11, letterSpacing: 0.4, color: pro ? colors.ink : colors.forest }}>{planBadgeText(user.plan)}</Text>
      </View>
      <View style={styles.curve} />
    </View>
  );
}

/** Minutes, streak and classes, with the Monday to Sunday bars. */
export function StatsCard({ stats }: { stats: Stats }) {
  const biggest = Math.max(0, ...stats.week.map((d) => d.minutes));
  return (
    <Card>
      <View style={{ flexDirection: 'row' }}>
        {[
          [compactNumber(stats.total_minutes), 'Minutes'],
          [compactNumber(stats.streak.current), 'Day streak'],
          [compactNumber(stats.classes_joined), 'Classes'],
        ].map(([value, label], i) => (
          <View key={label} style={[{ flex: 1, alignItems: 'center' }, i > 0 && { borderLeftWidth: 1, borderLeftColor: '#F0E8DB' }]}>
            <Text style={{ fontFamily: fonts.heading, fontSize: 22, color: colors.ink }}>{value}</Text>
            <Text style={{ fontFamily: fonts.bold, fontSize: 12, color: colors.ink, opacity: 0.65 }}>{label}</Text>
          </View>
        ))}
      </View>
      <View style={styles.week}>
        {stats.week.map((d) => (
          <View key={d.date} style={{ alignItems: 'center', gap: 5 }}>
            <View style={{ width: 22, height: barHeight(d.minutes, biggest), borderRadius: 8, backgroundColor: d.is_today ? colors.saffron : d.minutes ? colors.sage : colors.mist }} />
            <Text style={{ fontFamily: fonts.extra, fontSize: 11, color: colors.ink, opacity: d.is_future ? 0.4 : 0.9 }}>{d.weekday[0]}</Text>
          </View>
        ))}
      </View>
      <View style={{ flexDirection: 'row', justifyContent: 'space-between', marginTop: 12 }}>
        <Text style={styles.weekText}>This week</Text>
        <Text style={styles.weekText}>{stats.week_minutes} min</Text>
      </View>
    </Card>
  );
}

/** Upgrade card for Free members, plan card for Pro members. */
export function PlanPanel({ user, onPress }: { user: User; onPress: () => void }) {
  const pro = user.plan === 'pro';
  const status = user.subscription_status;
  const line = pro
    ? status === 'trialing' && user.trial_ends_at ? `Free trial ends ${dateOf(user.trial_ends_at)}.`
      : status === 'cancelled' ? `Cancelled. Access until ${user.pro_until ? dateOf(user.pro_until) : '-'}.`
      : `Access until ${user.pro_until ? dateOf(user.pro_until) : '-'}.`
    : 'All asanas, live classes and videos.';
  return (
    <View style={[styles.planPanel, { backgroundColor: pro ? '#2F6B5D' : colors.saffron }]}>
      <View style={{ flex: 1 }}>
        <Text style={{ fontFamily: fonts.heading, fontSize: 17, color: pro ? colors.white : colors.ink }}>{pro ? 'Praana Pro' : 'Unlock Praana Pro'}</Text>
        <Text style={{ fontFamily: fonts.body, fontSize: 13.5, color: pro ? colors.white : colors.ink, opacity: 0.9, marginTop: 3, marginBottom: 10 }}>{line}</Text>
        <Pressable onPress={onPress} accessibilityRole="button" style={[styles.planButton, { backgroundColor: pro ? colors.white : colors.ink }]}>
          <Text style={{ fontFamily: fonts.heading, fontSize: 14, color: pro ? colors.forest : colors.white }}>{pro ? 'Manage plan' : 'Upgrade now'}</Text>
        </Pressable>
      </View>
      <Text style={{ fontSize: 44 }}>👑</Text>
    </View>
  );
}

/** A row of achievement badges. Locked ones are grey. */
export function BadgeRow({ badges }: { badges: BadgeItem[] }) {
  return (
    <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={{ gap: 10, paddingHorizontal: space.xl, paddingVertical: 2 }} style={{ marginHorizontal: -space.xl }}>
      {badges.map((b) => (
        <View key={b.code} style={{ width: 84, alignItems: 'center' }} accessibilityLabel={`${b.name}, ${b.earned ? 'earned' : 'locked'}. ${b.description}`}>
          <View style={[styles.badgeIcon, !b.earned && { backgroundColor: '#E4E7E5', opacity: 0.6 }]}>
            <Text style={{ fontSize: 26, opacity: b.earned ? 1 : 0.5 }}>{badgeEmoji(b.icon)}</Text>
          </View>
          <Text style={{ fontFamily: fonts.extra, fontSize: 11.5, color: colors.ink, textAlign: 'center', marginTop: 6 }} numberOfLines={2}>{b.name}</Text>
        </View>
      ))}
    </ScrollView>
  );
}

/** One line in a menu card: icon, title, small text, and something on the right (arrow or switch). */
export function MenuRow({
  icon, title, subtitle, onPress, right, danger, last,
}: { icon: IconName; title: string; subtitle?: string; onPress?: () => void; right?: 'arrow' | React.ReactNode; danger?: boolean; last?: boolean }) {
  return (
    <Pressable
      onPress={onPress}
      disabled={!onPress}
      accessibilityRole={onPress ? 'button' : undefined}
      style={({ pressed }) => [styles.row, !last && { borderBottomWidth: 1, borderBottomColor: '#F4EDE1' }, pressed && { backgroundColor: '#FAF6EE' }]}
    >
      <View style={[styles.rowIcon, danger && { backgroundColor: '#F6DED6' }]}>
        <Ionicons name={icon} size={20} color={danger ? colors.error : colors.forest} />
      </View>
      <View style={{ flex: 1 }}>
        <Text style={{ fontFamily: fonts.bold, fontSize: 15.5, color: danger ? colors.error : colors.ink }}>{title}</Text>
        {!!subtitle && <Text style={{ fontFamily: fonts.semi, fontSize: 12.5, color: colors.ink, opacity: 0.6, marginTop: 1 }}>{subtitle}</Text>}
      </View>
      {right === 'arrow' ? <Ionicons name="chevron-forward" size={20} color={colors.ink} style={{ opacity: 0.35 }} /> : right}
    </Pressable>
  );
}

export function MenuCard({ children }: { children: React.ReactNode }) {
  return <View style={styles.menu}>{children}</View>;
}

export function Toggle({ value, onChange, label }: { value: boolean; onChange: (v: boolean) => void; label: string }) {
  return (
    <Switch
      value={value}
      onValueChange={onChange}
      accessibilityLabel={label}
      trackColor={{ false: colors.blush, true: colors.sage }}
      thumbColor={colors.white}
    />
  );
}

export function SectionTitle({ title, note }: { title: string; note?: string }) {
  return (
    <View style={{ flexDirection: 'row', justifyContent: 'space-between', alignItems: 'baseline', marginTop: space.xxl, marginBottom: 10 }}>
      <AppText variant="heading" style={{ fontSize: 18 }}>{title}</AppText>
      {!!note && <Text style={{ fontFamily: fonts.bold, fontSize: 13, color: colors.ink, opacity: 0.6 }}>{note}</Text>}
    </View>
  );
}

const styles = StyleSheet.create({
  hero: { backgroundColor: '#4E8272', alignItems: 'center', paddingTop: 30, paddingBottom: 64, paddingHorizontal: 20, overflow: 'hidden' },
  circle: { position: 'absolute', right: -60, top: -60, width: 190, height: 190, borderRadius: 95, backgroundColor: 'rgba(255,255,255,0.08)' },
  edit: { position: 'absolute', right: 18, top: 20, backgroundColor: 'rgba(255,255,255,0.2)', borderRadius: radius.pill, paddingHorizontal: 14, paddingVertical: 8, zIndex: 2 },
  avatar: { width: 84, height: 84, borderRadius: 42, backgroundColor: '#F3D9C4', borderWidth: 4, borderColor: 'rgba(255,255,255,0.4)', alignItems: 'center', justifyContent: 'center', marginTop: 12, marginBottom: 10, ...shadow },
  plan: { borderRadius: radius.pill, paddingHorizontal: 10, paddingVertical: 3 },
  curve: { position: 'absolute', left: '-10%', width: '120%', bottom: -1, height: 48, backgroundColor: colors.cream, borderTopLeftRadius: 400, borderTopRightRadius: 400 },
  week: { marginTop: 14, flexDirection: 'row', justifyContent: 'space-between', alignItems: 'flex-end', height: 78, paddingHorizontal: 6 },
  weekText: { fontFamily: fonts.bold, fontSize: 12.5, color: colors.ink, opacity: 0.65 },
  planPanel: { marginTop: 14, borderRadius: 24, padding: 18, flexDirection: 'row', alignItems: 'center', gap: 14 },
  planButton: { alignSelf: 'flex-start', borderRadius: radius.pill, paddingHorizontal: 18, paddingVertical: 10 },
  badgeIcon: { width: 62, height: 62, borderRadius: 31, backgroundColor: colors.saffron, alignItems: 'center', justifyContent: 'center', ...shadow },
  menu: { backgroundColor: colors.white, borderRadius: radius.card, overflow: 'hidden', ...shadow },
  row: { flexDirection: 'row', alignItems: 'center', gap: 14, paddingVertical: 12, paddingHorizontal: 16 },
  rowIcon: { width: 38, height: 38, borderRadius: 12, backgroundColor: colors.mist, alignItems: 'center', justifyContent: 'center' },
});
