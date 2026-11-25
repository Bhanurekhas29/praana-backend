import { Linking, Pressable, StyleSheet, Text, View } from 'react-native';

import type { ClassItem } from '@/api';
import { dayLabel, timeOf } from '@/lib/format';
import { colors, fonts, radius, shadow, space } from '@/theme';

import { Badge } from './ui';

/** Opens the Zoom link in the Zoom app or the browser. Only web addresses are opened. */
export function openZoom(url: string | null) {
  if (url && /^https?:\/\//i.test(url)) Linking.openURL(url);
}

/** What the button says and does, from what the server said about the class. */
function action(c: ClassItem, onLocked: () => void): { label: string; onPress: () => void; enabled: boolean; kind: 'join' | 'pro' | 'off' } {
  if (c.locked) return { label: 'Pro', onPress: onLocked, enabled: true, kind: 'pro' };
  if (c.status === 'cancelled') return { label: 'Cancelled', onPress: () => undefined, enabled: false, kind: 'off' };
  if (c.status === 'completed') return { label: 'Finished', onPress: () => undefined, enabled: false, kind: 'off' };
  if (c.can_join && c.zoom_url) return { label: 'Join', onPress: () => openZoom(c.zoom_url), enabled: true, kind: 'join' };
  const opens = dayLabel(c.join_opens_at) === 'Today' ? '' : `${dayLabel(c.join_opens_at)} `;
  return { label: `Opens
${opens}${timeOf(c.join_opens_at)}`, onPress: () => undefined, enabled: false, kind: 'off' };
}

// ------------------------------------------------------------------ the class that is on now
export function LiveNowCard({ item, onLocked }: { item: ClassItem; onLocked: () => void }) {
  const locked = item.locked;
  return (
    <View style={styles.now}>
      <View style={styles.ring} />
      <View style={styles.livePill}>
        <View style={styles.dot} />
        <Text style={styles.livePillText}>LIVE NOW</Text>
      </View>
      <Text style={styles.nowTitle}>{item.title}</Text>
      {item.instructor && (
        <View style={{ flexDirection: 'row', alignItems: 'center', gap: 10 }}>
          <View style={styles.avatar}><Text style={{ fontFamily: fonts.heading, color: colors.forest }}>{item.instructor.name[0]}</Text></View>
          <View>
            <Text style={{ fontFamily: fonts.heading, color: colors.white, fontSize: 14 }}>{item.instructor.name}</Text>
            <Text style={{ fontFamily: fonts.semi, color: colors.white, opacity: 0.8, fontSize: 12.5 }}>{item.level_label} · {item.duration_min} min</Text>
          </View>
        </View>
      )}
      <View style={styles.nowFoot}>
        <View>
          <Text style={{ fontFamily: fonts.bold, color: colors.white, fontSize: 13 }}>Started at {timeOf(item.starts_at)}</Text>
          <Badge plan={item.access} style={{ marginTop: 4 }} />
        </View>
        <Pressable
          onPress={locked ? onLocked : () => openZoom(item.zoom_url)}
          disabled={!locked && !item.zoom_url}
          accessibilityRole="button"
          style={[styles.joinBig, locked && { backgroundColor: colors.white }]}
        >
          <Text style={{ fontFamily: fonts.heading, fontSize: 15, color: locked ? '#8A5A2B' : colors.ink }}>{locked ? 'Upgrade to join' : 'Join Zoom'}</Text>
        </Pressable>
      </View>
    </View>
  );
}

// ------------------------------------------------------------------ a class in the list
export function ClassRow({ item, onLocked }: { item: ClassItem; onLocked: () => void }) {
  const a = action(item, onLocked);
  const [time, period] = timeOf(item.starts_at).split(' ');
  const dim = item.status === 'completed' || item.status === 'cancelled';
  return (
    <View style={[styles.row, dim && { opacity: 0.6 }]}>
      <View style={[styles.timeBlock, item.locked && { backgroundColor: '#F6E7C9' }]}>
        <Text style={{ fontFamily: fonts.heading, fontSize: 16, color: colors.ink }}>{time}</Text>
        <Text style={{ fontFamily: fonts.extra, fontSize: 11, color: colors.ink, opacity: 0.65 }}>{period}</Text>
      </View>
      <View style={{ flex: 1, minWidth: 0 }}>
        <Text style={styles.rowTitle} numberOfLines={2}>{item.title}</Text>
        <Text style={styles.rowMeta} numberOfLines={1}>
          {item.instructor?.name ?? 'Praana'} · {item.duration_min} min · {item.level_label}
        </Text>
        <Badge plan={item.access} />
      </View>
      <Pressable
        onPress={a.onPress}
        disabled={!a.enabled}
        accessibilityRole="button"
        accessibilityLabel={`${a.label} ${item.title}`}
        style={[styles.rowButton, a.kind === 'join' && { backgroundColor: colors.sage }, a.kind === 'pro' && { backgroundColor: colors.saffron }, a.kind === 'off' && { backgroundColor: colors.mist }]}
      >
        <Text style={{ fontFamily: fonts.heading, fontSize: a.kind === 'off' ? 12 : 13.5, lineHeight: a.kind === 'off' ? 16 : undefined, color: a.kind === 'join' ? colors.white : a.kind === 'pro' ? colors.ink : colors.forest, textAlign: 'center' }}>
          {a.kind === 'pro' ? '🔒 Pro' : a.label}
        </Text>
      </Pressable>
    </View>
  );
}

const styles = StyleSheet.create({
  now: { backgroundColor: '#2F5D55', borderRadius: 26, padding: 18, overflow: 'hidden', gap: 12, marginBottom: space.md },
  ring: { position: 'absolute', top: -70, right: -70, width: 220, height: 220, borderRadius: 110, backgroundColor: 'rgba(255,255,255,0.08)' },
  livePill: { flexDirection: 'row', alignItems: 'center', gap: 7, alignSelf: 'flex-start', backgroundColor: 'rgba(255,255,255,0.18)', borderRadius: radius.pill, paddingHorizontal: 11, paddingVertical: 5 },
  livePillText: { fontFamily: fonts.extra, fontSize: 12, color: colors.white },
  dot: { width: 8, height: 8, borderRadius: 4, backgroundColor: '#FFD27F' },
  nowTitle: { fontFamily: fonts.heading, fontSize: 23, color: colors.white, lineHeight: 29 },
  avatar: { width: 36, height: 36, borderRadius: 18, backgroundColor: colors.blush, alignItems: 'center', justifyContent: 'center' },
  nowFoot: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', gap: 10, borderTopWidth: 1, borderTopColor: 'rgba(255,255,255,0.2)', paddingTop: 14, marginTop: 4 },
  joinBig: { backgroundColor: colors.saffron, borderRadius: radius.pill, paddingHorizontal: 22, paddingVertical: 13 },
  row: { flexDirection: 'row', alignItems: 'center', gap: 14, backgroundColor: colors.white, borderRadius: radius.card, padding: 14, marginBottom: 10, ...shadow },
  timeBlock: { width: 62, alignItems: 'center', backgroundColor: colors.mist, borderRadius: 16, paddingVertical: 10 },
  rowTitle: { fontFamily: fonts.heading, fontSize: 15.5, color: colors.ink, lineHeight: 20 },
  rowMeta: { fontFamily: fonts.semi, fontSize: 12.5, color: colors.ink, opacity: 0.7, marginTop: 3, marginBottom: 6 },
  rowButton: { borderRadius: radius.pill, paddingHorizontal: 12, paddingVertical: 9, minWidth: 74, maxWidth: 112, alignItems: 'center' },
});
