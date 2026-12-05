import { Ionicons } from '@expo/vector-icons';
import { useFocusEffect, useRouter } from 'expo-router';
import { useCallback, useEffect, useRef, useState } from 'react';
import { ActivityIndicator, FlatList, Platform, Pressable, RefreshControl, ScrollView, StyleSheet, Text, TextInput, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

import { api, ApiError, type CategoryItem, type ContinueItem, type VideoItem } from '@/api';
import { ProNotice } from '@/components/Notice';
import { AppText, Button } from '@/components/ui';
import { ContinueCard, FeaturedCard, ShelfCard, VideoTile } from '@/components/video';
import { ALL, asanaQuery as videoQuery, FREE, YOUTUBE } from '@/lib/asanaQuery';
import { videoCountLine } from '@/lib/video';
import { colors, fonts, radius, shadow, space } from '@/theme';

const DEMO_NOTE = "The videos shown here are for the app's demo only, to show to the client. Once the app is finalised, the respective videos will be used.";

const PAGE = 20;

export default function VideoLibrary() {
  const router = useRouter();
  const [categories, setCategories] = useState<CategoryItem[]>([]);
  const [filter, setFilter] = useState(ALL);
  const [typed, setTyped] = useState('');
  const [search, setSearch] = useState('');
  const [items, setItems] = useState<VideoItem[]>([]);
  const [meta, setMeta] = useState({ total: 0, free: 0 });
  const [featured, setFeatured] = useState<VideoItem | null>(null);
  const [resume, setResume] = useState<ContinueItem[]>([]);
  const [youtube, setYoutube] = useState<VideoItem[]>([]); // free videos that play from YouTube
  const [loading, setLoading] = useState(true);
  const [loadingMore, setLoadingMore] = useState(false);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [pro, setPro] = useState(false);
  const latest = useRef(0);

  const home = filter === ALL && !search; // the featured banner and "Continue watching" show only on the plain list

  useEffect(() => {
    const t = setTimeout(() => setSearch(typed), 350);
    return () => clearTimeout(t);
  }, [typed]);

  useEffect(() => {
    api.videoCategories().then((r) => setCategories(r.data)).catch(() => undefined);
  }, []);

  const loadExtras = useCallback(async () => {
    // these are optional extras: if they fail the list still works
    const [f, c, y] = await Promise.allSettled([api.featuredVideo(), api.continueWatching(), api.videos({ provider: 'youtube', access: 'free', limit: 8 })]);
    if (f.status === 'fulfilled') setFeatured(f.value.data);
    if (c.status === 'fulfilled') setResume(c.value.data);
    if (y.status === 'fulfilled') setYoutube(y.value.data);
  }, []);

  const load = useCallback(async (mode: 'first' | 'refresh') => {
    const id = ++latest.current;
    if (mode === 'refresh') setRefreshing(true);
    else setLoading(true);
    setError(null);
    try {
      const page = await api.videos(videoQuery(filter, search, PAGE, 0));
      if (id !== latest.current) return;
      setItems(page.data);
      setMeta({ total: page.meta.total, free: page.meta.free });
      if (mode === 'refresh') loadExtras();
    } catch (e) {
      if (id !== latest.current) return;
      setError(e instanceof ApiError ? e.message : 'Something went wrong. Please try again.');
    } finally {
      if (id === latest.current) {
        setLoading(false);
        setRefreshing(false);
      }
    }
  }, [filter, search, loadExtras]);

  useEffect(() => {
    load('first');
  }, [load]);

  // coming back from the player: update "Continue watching"
  useFocusEffect(useCallback(() => { loadExtras(); }, [loadExtras]));

  async function loadMore() {
    if (loading || loadingMore || refreshing || items.length >= meta.total) return;
    const id = latest.current;
    setLoadingMore(true);
    try {
      const page = await api.videos(videoQuery(filter, search, PAGE, items.length));
      if (id === latest.current) setItems((old) => [...old, ...page.data]);
    } catch {
      /* the next scroll tries again */
    } finally {
      setLoadingMore(false);
    }
  }

  const open = (v: VideoItem) => (v.locked ? setPro(true) : router.push(`/video/${v.id}`));
  const chips = [ALL, FREE, ...(youtube.length || filter === YOUTUBE ? [YOUTUBE] : []), ...categories.map((c) => c.name)];

  const header = home ? (
    <View>
      {featured && <View style={{ marginBottom: space.sm }}><FeaturedCard item={featured} onPress={() => open(featured)} /></View>}
      {resume.length > 0 && (
        <>
          <AppText variant="heading" style={{ fontSize: 18, marginTop: space.lg, marginBottom: space.md }}>Continue watching</AppText>
          <ScrollView horizontal showsHorizontalScrollIndicator={false} style={{ marginHorizontal: -space.xl }} contentContainerStyle={{ paddingHorizontal: space.xl, gap: space.md }}>
            {resume.map((v) => <ContinueCard key={v.id} item={v} onPress={() => open(v)} />)}
          </ScrollView>
        </>
      )}
      {youtube.length > 0 && (
        <>
          <View style={styles.shelfHead}>
            <View style={{ flexDirection: 'row', alignItems: 'center', gap: 8 }}>
              <Ionicons name="logo-youtube" size={22} color="#E0392D" />
              <AppText variant="heading" style={{ fontSize: 18 }}>From YouTube</AppText>
            </View>
            <Pressable onPress={() => setFilter(YOUTUBE)} hitSlop={8} accessibilityRole="button" accessibilityLabel="See all YouTube videos">
              <Text style={{ fontFamily: fonts.bold, fontSize: 13.5, color: colors.sage }}>See all</Text>
            </Pressable>
          </View>
          <ScrollView horizontal showsHorizontalScrollIndicator={false} style={{ marginHorizontal: -space.xl }} contentContainerStyle={{ paddingHorizontal: space.xl, gap: space.md }}>
            {youtube.map((v) => <ShelfCard key={v.id} item={v} onPress={() => open(v)} />)}
          </ScrollView>
        </>
      )}
      <AppText variant="heading" style={{ fontSize: 18, marginTop: space.xl, marginBottom: space.md }}>All videos</AppText>
    </View>
  ) : undefined;

  return (
    <SafeAreaView edges={['top']} style={{ flex: 1, backgroundColor: colors.cream }}>
      <View style={{ paddingHorizontal: space.xl, paddingTop: space.lg }}>
        <AppText variant="title">Videos</AppText>
        <AppText variant="small" style={{ marginTop: 2, fontSize: 14 }}>{loading && !items.length ? ' ' : videoCountLine(meta.total, meta.free)}</AppText>

        {/* demo notice: remove this block (and DEMO_NOTE) once the real videos are in */}
        <View style={styles.demoNote} accessibilityRole="text">
          <Ionicons name="information-circle-outline" size={20} color={colors.forest} style={{ marginTop: 1 }} />
          <Text style={styles.demoText}>{DEMO_NOTE}</Text>
        </View>

        <View style={styles.search}>
          <Ionicons name="search" size={20} color={colors.sage} />
          <TextInput value={typed} onChangeText={setTyped} placeholder="Search videos" placeholderTextColor={colors.lock} autoCapitalize="none" autoCorrect={false}
            returnKeyType="search" style={styles.searchInput} accessibilityLabel="Search videos" />
          {!!typed && (
            <Pressable onPress={() => setTyped('')} hitSlop={10} accessibilityLabel="Clear search"><Ionicons name="close-circle" size={20} color={colors.lock} /></Pressable>
          )}
        </View>

        <FlatList horizontal data={chips} keyExtractor={(c) => c} showsHorizontalScrollIndicator={false} style={{ marginHorizontal: -space.xl, flexGrow: 0 }}
          contentContainerStyle={{ paddingHorizontal: space.xl, gap: 8, paddingVertical: space.md }}
          renderItem={({ item }) => (
            <Pressable onPress={() => setFilter(item)} style={[styles.chip, filter === item && { backgroundColor: colors.sage }]} accessibilityRole="button" accessibilityState={{ selected: filter === item }}>
              <Text style={{ fontFamily: fonts.bold, fontSize: 14, color: filter === item ? colors.white : colors.forest }}>{item}</Text>
            </Pressable>
          )}
        />
      </View>

      {loading && !items.length ? (
        <View style={styles.center}><ActivityIndicator size="large" color={colors.sage} /></View>
      ) : error && !items.length ? (
        <View style={styles.center}>
          <AppText variant="heading" style={{ textAlign: 'center' }}>Could not load the videos</AppText>
          <AppText style={{ textAlign: 'center', opacity: 0.7, marginVertical: space.md }}>{error}</AppText>
          <Button title="Try again" onPress={() => load('first')} style={{ alignSelf: 'stretch' }} />
        </View>
      ) : (
        <FlatList
          data={items}
          keyExtractor={(v) => String(v.id)}
          numColumns={2}
          columnWrapperStyle={{ gap: space.md }}
          contentContainerStyle={{ padding: space.xl, paddingTop: space.sm, gap: space.lg, flexGrow: 1 }}
          showsVerticalScrollIndicator={false}
          ListHeaderComponent={header}
          onEndReached={loadMore}
          onEndReachedThreshold={0.4}
          refreshControl={<RefreshControl refreshing={refreshing} onRefresh={() => load('refresh')} tintColor={colors.sage} />}
          ListEmptyComponent={
            <View style={styles.center}>
              <Text style={{ fontSize: 40 }}>🎬</Text>
              <AppText variant="heading" style={{ marginTop: space.md }}>No videos found</AppText>
              <AppText style={{ opacity: 0.7, marginTop: 4, textAlign: 'center' }}>Try another word or filter.</AppText>
            </View>
          }
          ListFooterComponent={loadingMore ? <ActivityIndicator color={colors.sage} style={{ marginVertical: space.lg }} /> : undefined}
          renderItem={({ item }) => <VideoTile item={item} onPress={() => open(item)} />}
        />
      )}

      <ProNotice visible={pro} title="This is a Pro video" text="Upgrade to unlock the full video library, live classes and downloads." buttonLabel="Maybe later" onClose={() => setPro(false)} />
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  demoNote: { flexDirection: 'row', gap: 8, backgroundColor: colors.mist, borderRadius: 14, paddingHorizontal: 12, paddingVertical: 10, marginTop: space.md },
  demoText: { flex: 1, fontFamily: fonts.body, fontSize: 12.5, lineHeight: 18, color: colors.forest },
  search: { flexDirection: 'row', alignItems: 'center', gap: 10, backgroundColor: colors.white, borderWidth: 2, borderColor: colors.mist, borderRadius: radius.pill, paddingHorizontal: 16, marginTop: space.lg, height: 50 },
  searchInput: { flex: 1, fontFamily: fonts.semi, fontSize: 16, color: colors.ink, height: 46, ...(Platform.OS === 'web' ? ({ outlineStyle: 'none' } as object) : {}) },
  chip: { backgroundColor: colors.white, borderRadius: radius.pill, paddingHorizontal: 16, paddingVertical: 9, ...shadow },
  shelfHead: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', marginTop: space.xl, marginBottom: space.md },
  center: { flex: 1, alignItems: 'center', justifyContent: 'center', padding: space.xxl },
});
