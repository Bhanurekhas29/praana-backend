import { Ionicons } from '@expo/vector-icons';
import { Image, Pressable, StyleSheet, Text, View } from 'react-native';

import type { ContinueItem, VideoItem } from '@/api';
import { colors, fonts, radius, shadow } from '@/theme';

import { Badge } from './ui';

// Until the admin uploads a thumbnail, each category gets its own colour.
const TINTS = ['#6FA38F', '#E8B9A3', '#8E8CB8', '#D9A25A', '#7FA3BC', '#9BC2B2'];
export const tint = (categoryId: number) => TINTS[Math.abs(categoryId) % TINTS.length];

/** The picture area of a video: thumbnail (or colour), play button, length, padlock, progress bar. */
export function VideoThumb({
  item, height, progress, showPlay = true,
}: { item: VideoItem; height: number | `${number}%`; progress?: number; showPlay?: boolean }) {
  return (
    <View style={[styles.thumb, { height, backgroundColor: tint(item.category_id) }, item.locked && { opacity: 0.65 }]}>
      {item.thumbnail ? <Image source={{ uri: item.thumbnail }} style={StyleSheet.absoluteFill} resizeMode="cover" /> : null}
      {showPlay && (
        <View style={styles.play}>
          <Ionicons name="play" size={18} color={colors.forest} style={{ marginLeft: 2 }} />
        </View>
      )}
      {item.provider === 'youtube' && (
        <View style={styles.yt} accessibilityLabel="YouTube video"><Ionicons name="logo-youtube" size={14} color={colors.white} /></View>
      )}
      <View style={styles.duration}><Text style={{ color: colors.white, fontFamily: fonts.bold, fontSize: 11 }}>{item.duration_text}</Text></View>
      {item.locked && (
        <View style={styles.lock}><Ionicons name="lock-closed" size={13} color={colors.ink} /></View>
      )}
      {!!progress && (
        <View style={styles.track}><View style={[styles.fill, { width: `${Math.max(4, progress)}%` }]} /></View>
      )}
    </View>
  );
}

const by = (v: VideoItem) => `${v.instructor?.name.split(' ')[0] ?? 'Praana'} · ${v.level_label}`;

/** A video in the two-column list. */
export function VideoTile({ item, onPress }: { item: VideoItem; onPress: () => void }) {
  return (
    <Pressable onPress={onPress} style={({ pressed }) => [styles.tile, pressed && { transform: [{ scale: 0.98 }] }]} accessibilityRole="button" accessibilityLabel={`${item.title}${item.locked ? ', Pro' : ''}`}>
      <VideoThumb item={item} height={104} />
      <Text style={styles.title} numberOfLines={2}>{item.title}</Text>
      <Text style={styles.meta} numberOfLines={1}>{by(item)}</Text>
      <Badge plan={item.access} />
    </Pressable>
  );
}

/** A video in the "Continue watching" row, with how far you got. */
export function ContinueCard({ item, onPress }: { item: ContinueItem; onPress: () => void }) {
  return (
    <Pressable onPress={onPress} style={({ pressed }) => [{ width: 176 }, pressed && { transform: [{ scale: 0.98 }] }]} accessibilityRole="button" accessibilityLabel={`Continue ${item.title}, ${item.percent} percent watched`}>
      <VideoThumb item={item} height={100} progress={item.percent} />
      <Text style={styles.title} numberOfLines={2}>{item.title}</Text>
      <Text style={styles.meta} numberOfLines={1}>{item.instructor?.name ?? 'Praana'}</Text>
    </Pressable>
  );
}

/** A video in a sideways shelf (for example "From YouTube"). */
export function ShelfCard({ item, onPress }: { item: VideoItem; onPress: () => void }) {
  return (
    <Pressable onPress={onPress} style={({ pressed }) => [{ width: 176 }, pressed && { transform: [{ scale: 0.98 }] }]} accessibilityRole="button" accessibilityLabel={`${item.title}${item.locked ? ', Pro' : ''}`}>
      <VideoThumb item={item} height={100} />
      <Text style={styles.title} numberOfLines={2}>{item.title}</Text>
      <Text style={styles.meta} numberOfLines={1}>{by(item)}</Text>
    </Pressable>
  );
}

/** The big banner at the top of the Videos screen. */
export function FeaturedCard({ item, onPress }: { item: VideoItem; onPress: () => void }) {
  return (
    <Pressable onPress={onPress} accessibilityRole="button" accessibilityLabel={`Featured: ${item.title}`} style={({ pressed }) => [styles.featured, { backgroundColor: tint(item.category_id) }, pressed && { transform: [{ scale: 0.99 }] }]}>
      {item.thumbnail ? <Image source={{ uri: item.thumbnail }} style={StyleSheet.absoluteFill} resizeMode="cover" /> : null}
      <View style={styles.shade} />
      <View style={[styles.play, { position: 'absolute', top: 16, right: 16, width: 46, height: 46, borderRadius: 23 }]}>
        <Ionicons name="play" size={20} color={colors.forest} style={{ marginLeft: 2 }} />
      </View>
      <View style={{ position: 'absolute', left: 16, right: 16, bottom: 14 }}>
        <View style={styles.featuredTag}><Text style={{ fontFamily: fonts.extra, fontSize: 11, color: colors.white, letterSpacing: 0.6 }}>FEATURED · {item.access === 'pro' ? 'PRO' : 'FREE'}</Text></View>
        <Text style={{ fontFamily: fonts.heading, fontSize: 20, color: colors.white, marginTop: 8 }} numberOfLines={2}>{item.title}</Text>
        <Text style={{ fontFamily: fonts.semi, fontSize: 13, color: colors.white, opacity: 0.92, marginTop: 2 }}>{item.instructor?.name ?? 'Praana'} · {item.duration_text} · {item.level_label}</Text>
      </View>
    </Pressable>
  );
}

const styles = StyleSheet.create({
  yt: { position: 'absolute', left: 8, top: 8, backgroundColor: '#E0392D', borderRadius: 8, paddingHorizontal: 6, paddingVertical: 3 },
  thumb: { borderRadius: 18, overflow: 'hidden', alignItems: 'center', justifyContent: 'center' },
  play: { width: 42, height: 42, borderRadius: 21, backgroundColor: 'rgba(255,255,255,0.9)', alignItems: 'center', justifyContent: 'center' },
  duration: { position: 'absolute', right: 8, bottom: 8, backgroundColor: 'rgba(0,0,0,0.5)', borderRadius: 8, paddingHorizontal: 8, paddingVertical: 2 },
  lock: { position: 'absolute', top: 8, right: 8, width: 28, height: 28, borderRadius: 14, backgroundColor: colors.saffron, alignItems: 'center', justifyContent: 'center' },
  track: { position: 'absolute', left: 0, right: 0, bottom: 0, height: 5, backgroundColor: 'rgba(255,255,255,0.45)' },
  fill: { height: '100%', backgroundColor: colors.saffron },
  tile: { flex: 1, maxWidth: '50%', gap: 4 },
  title: { fontFamily: fonts.heading, fontSize: 14, color: colors.ink, lineHeight: 19, marginTop: 6 },
  meta: { fontFamily: fonts.semi, fontSize: 12.5, color: colors.ink, opacity: 0.65, marginBottom: 2 },
  featured: { height: 176, borderRadius: 26, overflow: 'hidden', ...shadow },
  shade: { ...StyleSheet.absoluteFill, backgroundColor: 'rgba(0,0,0,0.28)' },
  featuredTag: { alignSelf: 'flex-start', backgroundColor: 'rgba(255,255,255,0.22)', borderRadius: radius.pill, paddingHorizontal: 10, paddingVertical: 3 },
});
