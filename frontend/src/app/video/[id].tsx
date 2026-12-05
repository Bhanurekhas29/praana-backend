import { Ionicons } from '@expo/vector-icons';
import { useLocalSearchParams, useRouter } from 'expo-router';
import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { ActivityIndicator, AppState, Linking, Pressable, ScrollView, StyleSheet, Text, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

import { api, ApiError, type BadgeBrief, type VideoDetail, type VideoItem } from '@/api';
import { Notice, ProNotice } from '@/components/Notice';
import { tint, VideoThumb } from '@/components/video';
import { VideoEmbed } from '@/components/VideoEmbed';
import { AppText, Badge, Button, ErrorState } from '@/components/ui';
import { clampSeconds, clock, embedFor, percent, practiceMinutes } from '@/lib/video';
import { colors, fonts, radius, shadow, space } from '@/theme';

const SAVE_EVERY_SECONDS = 15;

export default function VideoScreen() {
  const { id } = useLocalSearchParams<{ id: string }>();
  return <Player key={id} id={id} />; // a different video starts from a clean slate
}

function Player({ id }: { id: string }) {
  const router = useRouter();
  const [video, setVideo] = useState<VideoDetail | null>(null);
  const [error, setError] = useState<ApiError | null>(null);
  const [playing, setPlaying] = useState(false);
  const [startAt, setStartAt] = useState(0);
  const [seconds, setSeconds] = useState(0);
  const [favorite, setFavorite] = useState(false);
  const [finishing, setFinishing] = useState(false);
  const [done, setDone] = useState<{ minutes: number; badges: BadgeBrief[] } | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [pro, setPro] = useState<string | null>(null);

  const secondsRef = useRef(0); // watched so far
  const savedRef = useRef(0); // what the server already knows
  const videoRef = useRef<VideoDetail | null>(null);

  const load = useCallback(async () => {
    setError(null);
    setVideo(null);
    try {
      const v = await api.video(id);
      const resumeFrom = v.progress.completed ? 0 : clampSeconds(v.progress.seconds_watched, v.duration_seconds);
      videoRef.current = v;
      secondsRef.current = resumeFrom;
      savedRef.current = resumeFrom;
      setSeconds(resumeFrom);
      setFavorite(v.is_favorite);
      setVideo(v);
    } catch (e) {
      setError(e instanceof ApiError ? e : new ApiError(0, 'Something went wrong. Please try again.'));
    }
  }, [id]);

  useEffect(() => {
    load();
  }, [load]);

  /** Tell the server where the member has got to. Failures are ignored: the next save tries again. */
  const save = useCallback(async () => {
    const v = videoRef.current;
    const s = secondsRef.current;
    if (!v || s <= savedRef.current) return;
    savedRef.current = s;
    try {
      await api.saveProgress(v.id, { seconds_watched: s });
    } catch {
      savedRef.current = Math.max(0, s - SAVE_EVERY_SECONDS); // try again soon
    }
  }, []);

  // While the player is on, count the seconds (only while the app is in front) and save now and then.
  useEffect(() => {
    if (!playing) return;
    const timer = setInterval(() => {
      const v = videoRef.current;
      if (!v || AppState.currentState !== 'active') return;
      const next = clampSeconds(secondsRef.current + 1, v.duration_seconds);
      secondsRef.current = next;
      setSeconds(next);
      if (v.duration_seconds && next >= v.duration_seconds) setPlaying(false);
      if (next - savedRef.current >= SAVE_EVERY_SECONDS || (v.duration_seconds && next >= v.duration_seconds)) save();
    }, 1000);
    return () => clearInterval(timer);
  }, [playing, save]);

  // leaving the screen: save the last position
  useEffect(() => () => { save(); }, [save]);

  const embed = useMemo(() => (video ? embedFor(video.video_url, startAt) : null), [video, startAt]);
  // Save the last position first (for at most 1.5 seconds), so "Continue watching" is up to date when the list opens.
  const back = async () => {
    await Promise.race([save(), new Promise((resolve) => setTimeout(resolve, 1500))]);
    if (router.canGoBack()) router.back();
    else router.replace('/videos');
  };

  function play() {
    setStartAt(secondsRef.current);
    setPlaying(true);
  }

  async function toggleFavorite() {
    if (!video) return;
    const next = !favorite;
    setFavorite(next);
    try {
      if (next) await api.addFavorite('video', video.id);
      else await api.removeFavorite('video', video.id);
    } catch (e) {
      setFavorite(!next);
      setMessage(e instanceof ApiError ? e.message : 'Could not save that. Please try again.');
    }
  }

  async function markDone() {
    if (!video) return;
    setFinishing(true);
    try {
      await api.saveProgress(video.id, { seconds_watched: video.duration_seconds || secondsRef.current, completed: true });
      const minutes = practiceMinutes(video.duration_seconds || secondsRef.current);
      const res = await api.logPractice({ kind: 'video', video_id: video.id, minutes });
      savedRef.current = video.duration_seconds || secondsRef.current;
      setPlaying(false);
      setVideo({ ...video, progress: { seconds_watched: video.duration_seconds, completed: true } });
      setDone({ minutes: res.practice.minutes, badges: res.new_badges });
    } catch (e) {
      setMessage(e instanceof ApiError ? e.message : 'Could not save your practice. Please try again.');
    } finally {
      setFinishing(false);
    }
  }

  function openUpNext(v: VideoItem) {
    if (v.locked) setPro('This is a Pro video');
    else router.replace(`/video/${v.id}`);
  }

  // ---- loading, or could not be opened
  if (error) {
    if (error.code === 'pro_required') {
      return (
        <SafeAreaView style={styles.page}>
          <ProNotice visible title="This is a Pro video" text="Upgrade to unlock the full video library." buttonLabel="Go back" onClose={back} />
        </SafeAreaView>
      );
    }
    return (
      <SafeAreaView style={styles.page}>
        <ErrorState message={error.status === 404 ? 'This video is no longer available.' : error.message} onRetry={error.status === 404 ? back : load} />
      </SafeAreaView>
    );
  }
  if (!video) {
    return (
      <SafeAreaView style={[styles.page, { alignItems: 'center', justifyContent: 'center' }]}>
        <ActivityIndicator size="large" color={colors.sage} />
      </SafeAreaView>
    );
  }

  const completed = video.progress.completed;
  const watchedPercent = percent(seconds, video.duration_seconds);

  return (
    <SafeAreaView style={styles.page} edges={['top']}>
      <View style={styles.header}>
        <Pressable onPress={back} style={styles.round} accessibilityRole="button" accessibilityLabel="Back"><Ionicons name="chevron-back" size={24} color={colors.forest} /></Pressable>
        <View style={{ flex: 1 }} />
        <Badge plan={video.access} />
        <Pressable onPress={toggleFavorite} style={styles.round} accessibilityRole="button" accessibilityLabel={favorite ? 'Remove from favourites' : 'Save to favourites'} accessibilityState={{ selected: favorite }}>
          <Ionicons name={favorite ? 'heart' : 'heart-outline'} size={22} color={favorite ? colors.saffron : colors.forest} />
        </Pressable>
      </View>

      <ScrollView contentContainerStyle={{ padding: space.xl, paddingTop: space.sm, paddingBottom: 40 }} showsVerticalScrollIndicator={false}>
        {/* the player */}
        <View style={[styles.stage, { backgroundColor: tint(video.category_id) }]}>
          {playing && embed ? (
            <VideoEmbed url={embed.url} />
          ) : (
            <Pressable onPress={embed ? play : () => video.video_url.startsWith('https://') && Linking.openURL(video.video_url)} style={StyleSheet.absoluteFill} accessibilityRole="button" accessibilityLabel={embed ? 'Play video' : 'Open video in your browser'}>
              <VideoThumb item={video} height="100%" showPlay={false} />
              <View style={styles.center}>
                <View style={styles.bigPlay}><Ionicons name={embed ? 'play' : 'open-outline'} size={30} color={colors.forest} style={{ marginLeft: embed ? 4 : 0 }} /></View>
                <Text style={styles.playHint}>
                  {!embed ? 'Open in browser' : seconds > 0 && !completed ? `Resume from ${clock(seconds)}` : 'Play'}
                </Text>
              </View>
            </Pressable>
          )}
        </View>

        <View style={{ marginTop: space.sm }}>
          <View style={styles.track}><View style={[styles.fill, { width: `${watchedPercent}%` }]} /></View>
          <View style={{ flexDirection: 'row', justifyContent: 'space-between', marginTop: 6 }}>
            <Text style={styles.time}>{clock(seconds)}</Text>
            <Text style={styles.time}>{video.duration_text}</Text>
          </View>
        </View>

        <AppText variant="title" style={{ fontSize: 22, lineHeight: 28, marginTop: space.md }}>{video.title}</AppText>
        {video.instructor && (
          <View style={{ flexDirection: 'row', alignItems: 'center', gap: 10, marginTop: space.md }}>
            <View style={styles.avatar}><Text style={{ fontFamily: fonts.heading, fontSize: 15, color: colors.forest }}>{video.instructor.name[0]}</Text></View>
            <View>
              <Text style={{ fontFamily: fonts.heading, fontSize: 14, color: colors.ink }}>{video.instructor.name}</Text>
              <Text style={{ fontFamily: fonts.semi, fontSize: 12.5, color: colors.ink, opacity: 0.65 }}>{video.instructor.title || 'Instructor'}</Text>
            </View>
          </View>
        )}

        <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: 8, marginTop: space.lg }}>
          {[video.category, video.level_label, video.duration_text, completed ? 'Completed ✓' : null].filter(Boolean).map((t) => (
            <View key={t} style={styles.chip}><Text style={{ fontFamily: fonts.extra, fontSize: 12.5, color: colors.forest }}>{t}</Text></View>
          ))}
        </View>

        {!!video.description && <AppText style={{ opacity: 0.85, marginTop: space.lg }}>{video.description}</AppText>}
        {!!video.credit && <AppText variant="small" style={{ marginTop: space.sm }}>{video.credit}</AppText>}

        <View style={{ flexDirection: 'row', gap: 10, marginTop: space.lg }}>
          <Button title={completed ? 'Done again' : 'Mark done'} variant="secondary" onPress={markDone} loading={finishing} style={{ flex: 1 }} />
          <Button title="Download 🔒" variant="secondary" onPress={() => setPro('Downloads are a Pro feature')} style={{ flex: 1 }} />
        </View>

        {video.up_next.length > 0 && (
          <>
            <AppText variant="heading" style={{ fontSize: 17, marginTop: space.xxl, marginBottom: space.md }}>Up next</AppText>
            {video.up_next.map((v) => (
              <Pressable key={v.id} onPress={() => openUpNext(v)} style={styles.upRow} accessibilityRole="button" accessibilityLabel={`${v.title}${v.locked ? ', Pro' : ''}`}>
                <View style={{ width: 112 }}><VideoThumb item={v} height={68} showPlay={false} /></View>
                <View style={{ flex: 1 }}>
                  <Text style={{ fontFamily: fonts.heading, fontSize: 13.5, color: colors.ink, lineHeight: 18 }} numberOfLines={2}>{v.title}</Text>
                  <Text style={{ fontFamily: fonts.semi, fontSize: 12, color: colors.ink, opacity: 0.65, marginTop: 2 }}>{v.instructor?.name ?? 'Praana'} · {v.locked ? 'Pro' : 'Free'}</Text>
                </View>
              </Pressable>
            ))}
          </>
        )}
      </ScrollView>

      <Notice
        visible={!!done}
        title="Nice work!"
        text={done ? `${done.minutes} min added to your practice.${done.badges.length ? ` You earned: ${done.badges.map((b) => b.name).join(', ')}.` : ''}` : ''}
        buttonLabel="Done"
        onClose={() => setDone(null)}
      />
      <Notice visible={!!message} title="Something went wrong" text={message ?? ''} onClose={() => setMessage(null)} />
      <ProNotice visible={!!pro} title={pro ?? ''} text="Upgrade to unlock the full video library, live classes and downloads." buttonLabel="Maybe later" onClose={() => setPro(null)} />
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  page: { flex: 1, backgroundColor: colors.cream },
  header: { flexDirection: 'row', alignItems: 'center', gap: 10, paddingHorizontal: space.xl, paddingTop: space.md, paddingBottom: space.sm },
  round: { width: 42, height: 42, borderRadius: 21, backgroundColor: colors.white, alignItems: 'center', justifyContent: 'center', ...shadow },
  stage: { width: '100%', aspectRatio: 16 / 9, borderRadius: 22, overflow: 'hidden', backgroundColor: '#000' },
  center: { ...StyleSheet.absoluteFill, alignItems: 'center', justifyContent: 'center', gap: 10 },
  bigPlay: { width: 68, height: 68, borderRadius: 34, backgroundColor: 'rgba(255,255,255,0.92)', alignItems: 'center', justifyContent: 'center', ...shadow },
  playHint: { fontFamily: fonts.extra, fontSize: 13, color: colors.white, backgroundColor: 'rgba(0,0,0,0.35)', borderRadius: radius.pill, paddingHorizontal: 12, paddingVertical: 4, overflow: 'hidden' },
  track: { height: 5, borderRadius: 3, backgroundColor: colors.blush, overflow: 'hidden' },
  fill: { height: '100%', backgroundColor: colors.saffron },
  time: { fontFamily: fonts.bold, fontSize: 12, color: colors.ink, opacity: 0.7 },
  avatar: { width: 38, height: 38, borderRadius: 19, backgroundColor: colors.blush, alignItems: 'center', justifyContent: 'center' },
  chip: { backgroundColor: colors.white, borderRadius: radius.pill, paddingHorizontal: 12, paddingVertical: 6 },
  upRow: { flexDirection: 'row', gap: 12, alignItems: 'center', marginBottom: 10 },
});
