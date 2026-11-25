import { Ionicons } from '@expo/vector-icons';
import { useRouter } from 'expo-router';
import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { ActivityIndicator, FlatList, Image, Pressable, RefreshControl, ScrollView, StyleSheet, Text, View, type NativeScrollEvent, type NativeSyntheticEvent } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

import { api, ApiError, type CategoryItem, type Photo } from '@/api';
import { PhotoViewer } from '@/components/PhotoViewer';
import { tint } from '@/components/video';
import { AppText, Button } from '@/components/ui';
import { masonry, tileHeight } from '@/lib/gallery';
import { colors, fonts, radius, shadow, space } from '@/theme';

const PAGE = 30;
const ALL = 'All';

export default function Gallery() {
  const router = useRouter();
  const [albums, setAlbums] = useState<CategoryItem[]>([]);
  const [filter, setFilter] = useState(ALL);
  const [photos, setPhotos] = useState<Photo[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [loadingMore, setLoadingMore] = useState(false);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [open, setOpen] = useState<number | null>(null);
  const latest = useRef(0);

  useEffect(() => {
    api.albums().then((r) => setAlbums(r.data)).catch(() => undefined); // the tabs are optional
  }, []);

  const query = useCallback((offset: number) => ({ album: filter === ALL ? undefined : filter, limit: PAGE, offset }), [filter]);

  const load = useCallback(async (mode: 'first' | 'refresh') => {
    const id = ++latest.current;
    if (mode === 'refresh') setRefreshing(true);
    else setLoading(true);
    setError(null);
    try {
      const page = await api.photos(query(0));
      if (id !== latest.current) return;
      setPhotos(page.data);
      setTotal(page.meta.total);
    } catch (e) {
      if (id !== latest.current) return;
      setError(e instanceof ApiError ? e.message : 'Something went wrong. Please try again.');
    } finally {
      if (id === latest.current) {
        setLoading(false);
        setRefreshing(false);
      }
    }
  }, [query]);

  useEffect(() => {
    load('first');
  }, [load]);

  const loadMore = useCallback(async () => {
    if (loading || loadingMore || refreshing || photos.length >= total) return;
    const id = latest.current;
    setLoadingMore(true);
    try {
      const page = await api.photos(query(photos.length));
      if (id === latest.current) setPhotos((old) => [...old, ...page.data]);
    } catch {
      /* the next scroll tries again */
    } finally {
      setLoadingMore(false);
    }
  }, [loading, loadingMore, refreshing, photos.length, total, query]);

  const onScroll = (e: NativeSyntheticEvent<NativeScrollEvent>) => {
    const { layoutMeasurement, contentOffset, contentSize } = e.nativeEvent;
    if (contentOffset.y + layoutMeasurement.height > contentSize.height - 500) loadMore();
  };

  const columns = useMemo(() => masonry(photos.map((p) => tileHeight(p.id)), 2), [photos]);
  const allCount = albums.reduce((sum, a) => sum + a.count, 0);
  const tabs = [{ name: ALL, count: allCount }, ...albums.map((a) => ({ name: a.name, count: a.count }))];

  const back = () => (router.canGoBack() ? router.back() : router.replace('/'));

  return (
    <SafeAreaView edges={['top']} style={{ flex: 1, backgroundColor: colors.cream }}>
      <View style={styles.header}>
        <Pressable onPress={back} style={styles.round} accessibilityRole="button" accessibilityLabel="Back"><Ionicons name="chevron-back" size={24} color={colors.forest} /></Pressable>
        <View style={{ flex: 1 }}>
          <AppText variant="title" style={{ fontSize: 26 }}>Gallery</AppText>
          <AppText variant="small" style={{ fontSize: 13.5 }}>Moments from the Praana community</AppText>
        </View>
      </View>

      <FlatList
        horizontal
        data={tabs}
        keyExtractor={(t) => t.name}
        showsHorizontalScrollIndicator={false}
        style={{ flexGrow: 0 }}
        contentContainerStyle={{ paddingHorizontal: space.xl, gap: 8, paddingVertical: space.md }}
        renderItem={({ item }) => {
          const on = filter === item.name;
          return (
            <Pressable onPress={() => setFilter(item.name)} style={[styles.tab, on && { backgroundColor: colors.sage }]} accessibilityRole="button" accessibilityState={{ selected: on }}>
              <Text style={{ fontFamily: fonts.bold, fontSize: 14, color: on ? colors.white : colors.forest }}>{item.name}</Text>
              <View style={[styles.tabCount, on && { backgroundColor: 'rgba(255,255,255,0.25)' }]}>
                <Text style={{ fontFamily: fonts.extra, fontSize: 11, color: on ? colors.white : colors.forest }}>{item.count}</Text>
              </View>
            </Pressable>
          );
        }}
      />

      {loading && !photos.length ? (
        <View style={styles.center}><ActivityIndicator size="large" color={colors.sage} /></View>
      ) : error && !photos.length ? (
        <View style={styles.center}>
          <AppText variant="heading" style={{ textAlign: 'center' }}>Could not load the photos</AppText>
          <AppText style={{ textAlign: 'center', opacity: 0.7, marginVertical: space.md }}>{error}</AppText>
          <Button title="Try again" onPress={() => load('first')} style={{ alignSelf: 'stretch' }} />
        </View>
      ) : photos.length === 0 ? (
        <View style={styles.center}>
          <Text style={{ fontSize: 40 }}>📷</Text>
          <AppText variant="heading" style={{ marginTop: space.md }}>No photos yet</AppText>
          <AppText style={{ opacity: 0.7, marginTop: 4, textAlign: 'center' }}>Photos added to this album will show up here.</AppText>
        </View>
      ) : (
        <ScrollView
          contentContainerStyle={{ padding: space.xl, paddingTop: space.sm, paddingBottom: 40 }}
          showsVerticalScrollIndicator={false}
          onScroll={onScroll}
          scrollEventThrottle={200}
          refreshControl={<RefreshControl refreshing={refreshing} onRefresh={() => load('refresh')} tintColor={colors.sage} />}
        >
          <AppText variant="small" style={{ marginBottom: space.md }}>{total} {total === 1 ? 'photo' : 'photos'}</AppText>
          <View style={{ flexDirection: 'row', gap: 12 }}>
            {columns.map((col, c) => (
              <View key={c} style={{ flex: 1, gap: 12 }}>
                {col.map((i) => <Tile key={photos[i].id} photo={photos[i]} onPress={() => setOpen(i)} />)}
              </View>
            ))}
          </View>
          {loadingMore && <ActivityIndicator color={colors.sage} style={{ marginTop: space.lg }} />}
        </ScrollView>
      )}

      {open !== null && <PhotoViewer photos={photos} startIndex={open} onClose={() => setOpen(null)} onNearEnd={loadMore} />}
    </SafeAreaView>
  );
}

function Tile({ photo, onPress }: { photo: Photo; onPress: () => void }) {
  return (
    <Pressable onPress={onPress} accessibilityRole="button" accessibilityLabel={`${photo.caption}, ${photo.album}`}
      style={({ pressed }) => [styles.tile, { height: tileHeight(photo.id), backgroundColor: tint(photo.album_id) }, pressed && { transform: [{ scale: 0.98 }] }]}>
      {photo.image ? <Image source={{ uri: photo.image }} style={StyleSheet.absoluteFill} resizeMode="cover" /> : <Ionicons name="image-outline" size={34} color="rgba(255,255,255,0.6)" />}
      <View style={styles.cap}><Text style={styles.capText} numberOfLines={2}>{photo.caption}</Text></View>
    </Pressable>
  );
}

const styles = StyleSheet.create({
  header: { flexDirection: 'row', alignItems: 'center', gap: 12, paddingHorizontal: space.xl, paddingTop: space.md },
  round: { width: 42, height: 42, borderRadius: 21, backgroundColor: colors.white, alignItems: 'center', justifyContent: 'center', ...shadow },
  tab: { flexDirection: 'row', alignItems: 'center', gap: 7, backgroundColor: colors.white, borderRadius: radius.pill, paddingHorizontal: 14, paddingVertical: 8, ...shadow },
  tabCount: { backgroundColor: colors.mist, borderRadius: radius.pill, paddingHorizontal: 7, paddingVertical: 1 },
  center: { flex: 1, alignItems: 'center', justifyContent: 'center', padding: space.xxl },
  tile: { borderRadius: 20, overflow: 'hidden', alignItems: 'center', justifyContent: 'center' },
  cap: { position: 'absolute', left: 0, right: 0, bottom: 0, backgroundColor: 'rgba(0,0,0,0.38)', paddingHorizontal: 12, paddingVertical: 8 },
  capText: { fontFamily: fonts.bold, fontSize: 12.5, color: colors.white },
});
