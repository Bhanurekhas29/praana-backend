import { Ionicons } from '@expo/vector-icons';
import { useFocusEffect, useRouter } from 'expo-router';
import { useCallback, useState } from 'react';
import { Pressable, RefreshControl, ScrollView, Text, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

import { api, ApiError, type AsanaItem, type VideoItem } from '@/api';
import { ProNotice } from '@/components/Notice';
import { tint } from '@/components/video';
import { AppText, Button, ErrorBanner, ErrorState, Loading } from '@/components/ui';
import { colors, fonts, radius, shadow, space } from '@/theme';

type Kind = 'asana' | 'video';

export default function Favorites() {
  const router = useRouter();
  const [asanas, setAsanas] = useState<AsanaItem[]>([]);
  const [videos, setVideos] = useState<VideoItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [refreshing, setRefreshing] = useState(false);
  const [pro, setPro] = useState(false);
  const [removeError, setRemoveError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setError(null);
    try {
      const res = await api.favorites();
      setAsanas(res.asanas);
      setVideos(res.videos);
    } catch (e) {
      setError(e instanceof ApiError && e.code === 'network' ? 'No connection. Check your internet and try again.' : 'Could not load your favourites. Please try again.');
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, []);

  // reload when this screen is shown again (a heart may have been changed on a detail page)
  useFocusEffect(useCallback(() => { load(); }, [load]));

  const back = () => (router.canGoBack() ? router.back() : router.replace('/'));

  async function remove(kind: Kind, id: number) {
    setRemoveError(null);
    const before = { asanas, videos };
    if (kind === 'asana') setAsanas((l) => l.filter((a) => a.id !== id));
    else setVideos((l) => l.filter((v) => v.id !== id));
    try {
      await api.removeFavorite(kind, id);
    } catch {
      setAsanas(before.asanas);
      setVideos(before.videos);
      setRemoveError('Could not remove it. Please try again.');
    }
  }

  if (loading) return <Loading />;
  if (error && !asanas.length && !videos.length) return <ErrorState message={error} onRetry={() => { setLoading(true); load(); }} />;

  const empty = !asanas.length && !videos.length;

  return (
    <SafeAreaView edges={['top']} style={{ flex: 1, backgroundColor: colors.cream }}>
      <View style={{ flexDirection: 'row', alignItems: 'center', gap: 12, paddingHorizontal: space.xl, paddingTop: space.md, paddingBottom: space.md }}>
        <Pressable onPress={back} style={{ width: 42, height: 42, borderRadius: 21, backgroundColor: colors.white, alignItems: 'center', justifyContent: 'center', ...shadow }} accessibilityRole="button" accessibilityLabel="Back">
          <Ionicons name="chevron-back" size={24} color={colors.forest} />
        </Pressable>
        <View style={{ flex: 1 }}>
          <AppText variant="title" style={{ fontSize: 26 }}>My favourites</AppText>
          <AppText variant="small" style={{ fontSize: 13.5 }}>Saved poses and videos</AppText>
        </View>
      </View>

      <ScrollView
        contentContainerStyle={{ padding: space.xl, paddingTop: space.sm, paddingBottom: 40, flexGrow: 1 }}
        showsVerticalScrollIndicator={false}
        refreshControl={<RefreshControl refreshing={refreshing} onRefresh={() => { setRefreshing(true); load(); }} tintColor={colors.sage} />}
      >
        <ErrorBanner message={removeError} />
        {empty ? (
          <View style={{ flex: 1, alignItems: 'center', justifyContent: 'center', paddingVertical: 60 }}>
            <Text style={{ fontSize: 40 }}>🤍</Text>
            <AppText variant="heading" style={{ marginTop: space.md }}>Nothing saved yet</AppText>
            <AppText style={{ opacity: 0.7, marginTop: 4, marginBottom: space.xl, textAlign: 'center' }}>Tap the heart on a pose or a video to keep it here.</AppText>
            <Button title="Browse asanas" onPress={() => router.replace('/asanas')} style={{ alignSelf: 'stretch' }} />
          </View>
        ) : (
          <>
            {asanas.length > 0 && <Heading text={`Asanas (${asanas.length})`} />}
            {asanas.map((a) => (
              <Row key={`a${a.id}`} color={tint(a.category_id)} icon="body-outline" title={a.name} meta={`${a.category} · ${a.level_label} · ${a.duration_text}`} locked={a.locked}
                onPress={() => (a.locked ? setPro(true) : router.push(`/asana/${a.id}`))} onRemove={() => remove('asana', a.id)} />
            ))}
            {videos.length > 0 && <Heading text={`Videos (${videos.length})`} />}
            {videos.map((v) => (
              <Row key={`v${v.id}`} color={tint(v.category_id)} icon="play-outline" title={v.title} meta={`${v.category} · ${v.duration_text}`} locked={v.locked}
                onPress={() => (v.locked ? setPro(true) : router.push(`/video/${v.id}`))} onRemove={() => remove('video', v.id)} />
            ))}
          </>
        )}
      </ScrollView>

      <ProNotice visible={pro} title="This is Pro" text="Upgrade to open every asana and video." onClose={() => setPro(false)} />
    </SafeAreaView>
  );
}

function Heading({ text }: { text: string }) {
  return <AppText variant="heading" style={{ fontSize: 17, marginTop: space.lg, marginBottom: space.sm }}>{text}</AppText>;
}

function Row({ color, icon, title, meta, locked, onPress, onRemove }: {
  color: string; icon: 'body-outline' | 'play-outline'; title: string; meta: string; locked: boolean; onPress: () => void; onRemove: () => void;
}) {
  // two buttons side by side (not one inside the other), so it is valid on the web too
  return (
    <View style={{ flexDirection: 'row', alignItems: 'center', backgroundColor: colors.white, borderRadius: radius.card - 6, marginBottom: 10, ...shadow }}>
      <Pressable onPress={onPress} accessibilityRole="button" accessibilityLabel={`${title}${locked ? ', Pro' : ''}`}
        style={({ pressed }) => [{ flex: 1, flexDirection: 'row', alignItems: 'center', gap: 12, padding: 12, borderRadius: radius.card - 6 }, pressed && { opacity: 0.85 }]}>
        <View style={{ width: 54, height: 54, borderRadius: 16, backgroundColor: color, alignItems: 'center', justifyContent: 'center', opacity: locked ? 0.65 : 1 }}>
          <Ionicons name={icon} size={26} color="rgba(255,255,255,0.9)" />
        </View>
        <View style={{ flex: 1 }}>
          <Text style={{ fontFamily: fonts.heading, fontSize: 15, color: colors.ink }} numberOfLines={1}>{title}</Text>
          <Text style={{ fontFamily: fonts.semi, fontSize: 12.5, color: colors.ink, opacity: 0.65, marginTop: 2 }} numberOfLines={1}>{meta}</Text>
        </View>
        {locked && <View style={{ backgroundColor: colors.saffron, borderRadius: radius.pill, paddingHorizontal: 8, paddingVertical: 2 }}><Text style={{ fontFamily: fonts.extra, fontSize: 10.5, color: colors.ink }}>PRO</Text></View>}
      </Pressable>
      <Pressable onPress={onRemove} hitSlop={8} accessibilityRole="button" accessibilityLabel={`Remove ${title} from favourites`} style={{ paddingHorizontal: 14, paddingVertical: 18 }}>
        <Ionicons name="heart" size={22} color={colors.error} />
      </Pressable>
    </View>
  );
}
