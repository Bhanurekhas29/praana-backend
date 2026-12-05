import { Ionicons } from '@expo/vector-icons';
import { Image, Pressable, StyleSheet, Text, View, useWindowDimensions } from 'react-native';

import type { AsanaItem, ClassItem, HomeResponse, Photo, VideoItem } from '@/api';
import { dayLabel, timeOf } from '@/lib/format';
import { colors, fonts, radius, shadow, space } from '@/theme';

import { openZoom } from './live';
import { PoseArt } from './PoseArt';
import { AppText, Badge, Card } from './ui';

export function SectionHeader({ title, onSeeAll }: { title: string; onSeeAll?: () => void }) {
  return (
    <View style={{ flexDirection: 'row', justifyContent: 'space-between', alignItems: 'baseline', marginTop: space.xxl, marginBottom: space.md }}>
      <AppText variant="heading">{title}</AppText>
      {onSeeAll && (
        <Pressable onPress={onSeeAll} hitSlop={8}>
          <Text style={{ fontFamily: fonts.extra, color: colors.sage, fontSize: 14 }}>See all</Text>
        </Pressable>
      )}
    </View>
  );
}

// ------------------------------------------------------------------ streak
const ABSENT_RED = '#D9604B';

/** Green = present, red = absent, saffron = today (unless an admin marked it absent), pale = nothing to show. */
function dayColor(status: HomeResponse['streak']['week'][number]['status'], isToday: boolean) {
  if (status === 'absent') return ABSENT_RED;
  if (isToday) return colors.saffron;
  return status === 'present' ? colors.sage : colors.mist;
}

function dayLabelFor(status: string, isToday: boolean) {
  if (status === 'present') return isToday ? 'present today' : 'present';
  if (status === 'absent') return 'absent';
  if (status === 'pending') return 'today';
  return status === 'upcoming' ? 'coming up' : 'before you joined';
}

export function StreakCard({ streak }: { streak: HomeResponse['streak'] }) {
  return (
    <Card>
      <View style={{ flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' }}>
        <AppText variant="heading" style={{ fontSize: 17 }}>🔥 {streak.current}-day streak</AppText>
        <AppText variant="small">{streak.today_minutes} min today</AppText>
      </View>
      <View style={{ flexDirection: 'row', justifyContent: 'space-between', marginTop: space.lg, paddingHorizontal: 4 }}>
        {streak.week.map((d) => (
          <View key={d.date} style={{ alignItems: 'center', gap: 6 }} accessible accessibilityLabel={`${d.weekday}: ${dayLabelFor(d.status, d.is_today)}`}>
            <View style={{ width: 28, height: 12, borderRadius: 6, backgroundColor: dayColor(d.status, d.is_today) }} />
            <Text style={{ fontFamily: fonts.extra, fontSize: 11, color: colors.ink, opacity: d.status === 'upcoming' || d.status === 'none' ? 0.4 : 0.9 }}>{d.weekday[0]}</Text>
          </View>
        ))}
      </View>
      <View style={{ flexDirection: 'row', gap: 14, marginTop: space.md }}>
        {([['Present', colors.sage], ['Absent', ABSENT_RED], ['Today', colors.saffron]] as const).map(([label, color]) => (
          <View key={label} style={{ flexDirection: 'row', alignItems: 'center', gap: 5 }}>
            <View style={{ width: 8, height: 8, borderRadius: 4, backgroundColor: color }} />
            <AppText variant="small" style={{ fontSize: 11 }}>{label}</AppText>
          </View>
        ))}
      </View>
    </Card>
  );
}

// ------------------------------------------------------------------ live classes
export function ClassCard({ item, onLocked, width }: { item: ClassItem; onLocked: () => void; width: number }) {
  const live = item.status === 'live';
  const when = live
    ? `LIVE · ${timeOf(item.starts_at)}`
    : `${dayLabel(item.starts_at)} · ${timeOf(item.starts_at)}`;
  const bg = item.access === 'pro' ? '#9A6A2B' : live ? '#2F5D55' : colors.sage;

  let button: { label: string; onPress: () => void; enabled: boolean; light?: boolean };
  if (item.locked) button = { label: 'Upgrade to join', onPress: onLocked, enabled: true, light: true };
  else if (item.can_join && item.zoom_url) button = { label: 'Join Zoom', onPress: () => openZoom(item.zoom_url), enabled: true };
  else if (item.status === 'completed' || item.status === 'cancelled') button = { label: item.status === 'cancelled' ? 'Cancelled' : 'Finished', onPress: () => undefined, enabled: false };
  else button = { label: `Opens ${dayLabel(item.join_opens_at) === 'Today' ? '' : dayLabel(item.join_opens_at) + ' '}${timeOf(item.join_opens_at)}`.replace('  ', ' '), onPress: () => undefined, enabled: false };

  return (
    <View style={[styles.classCard, { width, backgroundColor: bg }]}>
      <View style={styles.ring} />
      <View style={{ flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' }}>
        <View style={styles.pill}>
          {live && <View style={styles.liveDot} />}
          <Text style={styles.pillText}>{when}</Text>
        </View>
        <View style={[styles.tag, { backgroundColor: item.access === 'pro' ? colors.saffron : colors.mist }]}>
          <Text style={{ fontFamily: fonts.extra, fontSize: 11, color: item.access === 'pro' ? colors.ink : colors.forest }}>{item.access === 'pro' ? 'PRO' : 'FREE'}</Text>
        </View>
      </View>
      <Text style={styles.classTitle} numberOfLines={2}>{item.title}</Text>
      {item.instructor && (
        <View style={{ flexDirection: 'row', alignItems: 'center', gap: 10 }}>
          <View style={styles.avatar}><Text style={{ fontFamily: fonts.heading, color: colors.forest }}>{item.instructor.name[0]}</Text></View>
          <View>
            <Text style={{ fontFamily: fonts.heading, color: colors.white, fontSize: 14 }}>{item.instructor.name}</Text>
            <Text style={{ fontFamily: fonts.semi, color: colors.white, opacity: 0.8, fontSize: 12.5 }}>{item.instructor.title || 'Instructor'}</Text>
          </View>
        </View>
      )}
      <View style={styles.classFoot}>
        <Text style={{ fontFamily: fonts.bold, color: colors.white, fontSize: 13 }}>{item.duration_min} min · {item.level_label}</Text>
        <Pressable
          onPress={button.onPress}
          disabled={!button.enabled}
          accessibilityRole="button"
          style={[styles.joinButton, button.light ? { backgroundColor: colors.white } : { backgroundColor: colors.saffron }, !button.enabled && { backgroundColor: 'rgba(255,255,255,0.25)' }]}
        >
          <Text style={{ fontFamily: fonts.heading, fontSize: 14, color: button.enabled ? (button.light ? '#8A5A2B' : colors.ink) : colors.white }}>{button.label}</Text>
        </Pressable>
      </View>
    </View>
  );
}

export function ClassList({ items, onLocked }: { items: ClassItem[]; onLocked: () => void }) {
  const { width } = useWindowDimensions();
  const cardWidth = Math.min(width - 56, 380);
  if (!items.length) {
    return (
      <Card>
        <AppText variant="heading" style={{ fontSize: 16 }}>No live classes right now</AppText>
        <AppText variant="small" style={{ marginTop: 4 }}>New classes appear here when they are scheduled.</AppText>
      </Card>
    );
  }
  return (
    <View style={{ flexDirection: 'row', gap: space.md }}>
      {items.map((c) => <ClassCard key={c.id} item={c} onLocked={onLocked} width={cardWidth} />)}
    </View>
  );
}

// ------------------------------------------------------------------ asanas, videos, photos
export function AsanaCard({ item, onPress }: { item: AsanaItem; onPress: () => void }) {
  return (
    <Pressable onPress={onPress} style={({ pressed }) => [styles.asana, pressed && { transform: [{ scale: 0.98 }] }]}>
      <View style={[styles.asanaPic, item.locked && { backgroundColor: '#E4E7E5' }]}>
        <PoseArt name={item.name} size={84} imageUri={item.cover_image} dim={item.locked} fill />
        {item.locked && <LockBadge />}
      </View>
      <Text style={styles.cardTitle} numberOfLines={1}>{item.name}</Text>
      <Badge plan={item.access} />
    </Pressable>
  );
}

export function VideoCard({ item, onPress }: { item: VideoItem; onPress: () => void }) {
  return (
    <Pressable onPress={onPress} style={({ pressed }) => [styles.video, pressed && { transform: [{ scale: 0.98 }] }]}>
      <View style={[styles.videoThumb, item.locked && { opacity: 0.6 }]}>
        {item.thumbnail ? <Image source={{ uri: item.thumbnail }} style={StyleSheet.absoluteFill} /> : null}
        <View style={styles.play}><Ionicons name="play" size={18} color={colors.forest} /></View>
        <View style={styles.duration}><Text style={{ color: colors.white, fontFamily: fonts.bold, fontSize: 11 }}>{item.duration_text}</Text></View>
        {item.locked && <LockBadge />}
      </View>
      <Text style={styles.cardTitle} numberOfLines={1}>{item.title}</Text>
      <Text style={{ fontFamily: fonts.semi, fontSize: 12.5, color: colors.ink, opacity: 0.65 }} numberOfLines={1}>
        {item.instructor?.name.split(' ')[0] ?? 'Praana'} · {item.level_label}
      </Text>
    </Pressable>
  );
}

export function PhotoRow({ photos, onPress }: { photos: Photo[]; onPress: () => void }) {
  const tints = [colors.sage, colors.saffron, colors.blush];
  return (
    <View style={{ flexDirection: 'row', gap: 8 }}>
      {photos.map((p, i) => (
        <Pressable key={p.id} onPress={onPress} style={{ flex: 1, aspectRatio: 1, borderRadius: 16, overflow: 'hidden', backgroundColor: tints[i % 3], alignItems: 'center', justifyContent: 'center' }}>
          {p.image ? <Image source={{ uri: p.image }} style={StyleSheet.absoluteFill} resizeMode="cover" /> : <Ionicons name="image-outline" size={30} color={colors.white} />}
        </Pressable>
      ))}
    </View>
  );
}

function LockBadge() {
  return (
    <View style={styles.lock}>
      <Ionicons name="lock-closed" size={13} color={colors.ink} />
    </View>
  );
}

const styles = StyleSheet.create({
  classCard: { borderRadius: 26, padding: 18, overflow: 'hidden', minHeight: 232, justifyContent: 'space-between', gap: 12 },
  ring: { position: 'absolute', top: -70, right: -70, width: 200, height: 200, borderRadius: 100, backgroundColor: 'rgba(255,255,255,0.08)' },
  pill: { flexDirection: 'row', alignItems: 'center', gap: 7, backgroundColor: 'rgba(255,255,255,0.18)', borderRadius: radius.pill, paddingHorizontal: 11, paddingVertical: 5 },
  pillText: { fontFamily: fonts.extra, fontSize: 12, color: colors.white },
  liveDot: { width: 8, height: 8, borderRadius: 4, backgroundColor: '#FFD27F' },
  tag: { borderRadius: radius.pill, paddingHorizontal: 10, paddingVertical: 4 },
  classTitle: { fontFamily: fonts.heading, fontSize: 22, color: colors.white, lineHeight: 28 },
  avatar: { width: 36, height: 36, borderRadius: 18, backgroundColor: colors.blush, alignItems: 'center', justifyContent: 'center' },
  classFoot: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', gap: 10, borderTopWidth: 1, borderTopColor: 'rgba(255,255,255,0.2)', paddingTop: 14 },
  joinButton: { borderRadius: radius.pill, paddingHorizontal: 18, paddingVertical: 11 },
  asana: { width: 136, backgroundColor: colors.white, borderRadius: 20, padding: 10, gap: 6, ...shadow },
  asanaPic: { height: 110, borderRadius: 14, backgroundColor: colors.mist, alignItems: 'center', justifyContent: 'center', overflow: 'hidden' },
  cardTitle: { fontFamily: fonts.heading, fontSize: 14, color: colors.ink, marginTop: 4 },
  video: { width: 200, gap: 4 },
  videoThumb: { height: 116, borderRadius: 18, backgroundColor: colors.sage, alignItems: 'center', justifyContent: 'center', overflow: 'hidden' },
  play: { width: 42, height: 42, borderRadius: 21, backgroundColor: 'rgba(255,255,255,0.88)', alignItems: 'center', justifyContent: 'center' },
  duration: { position: 'absolute', right: 8, bottom: 8, backgroundColor: 'rgba(0,0,0,0.5)', borderRadius: 8, paddingHorizontal: 8, paddingVertical: 2 },
  lock: { position: 'absolute', top: 8, right: 8, width: 28, height: 28, borderRadius: 14, backgroundColor: colors.saffron, alignItems: 'center', justifyContent: 'center' },
});
