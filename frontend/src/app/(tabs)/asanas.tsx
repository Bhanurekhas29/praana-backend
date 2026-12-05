import { Ionicons } from '@expo/vector-icons';
import { useRouter } from 'expo-router';
import { useCallback, useEffect, useRef, useState } from 'react';
import { ActivityIndicator, FlatList, Platform, Pressable, RefreshControl, StyleSheet, Text, TextInput, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

import { api, ApiError, type AsanaItem, type CategoryItem } from '@/api';
import { ProNotice } from '@/components/Notice';
import { PoseArt } from '@/components/PoseArt';
import { AppText, Badge, Button } from '@/components/ui';
import { ALL, asanaQuery, countLine, FREE } from '@/lib/asanaQuery';
import { colors, fonts, radius, shadow, space } from '@/theme';

const PAGE = 20;

export default function AsanaLibrary() {
  const router = useRouter();
  const [categories, setCategories] = useState<CategoryItem[]>([]);
  const [filter, setFilter] = useState(ALL);
  const [search, setSearch] = useState('');
  const [typed, setTyped] = useState('');
  const [items, setItems] = useState<AsanaItem[]>([]);
  const [meta, setMeta] = useState({ total: 0, free: 0 });
  const [loading, setLoading] = useState(true);
  const [loadingMore, setLoadingMore] = useState(false);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [pro, setPro] = useState(false);
  const latest = useRef(0); // ignore answers that arrive after a newer search

  // wait until the member stops typing before searching
  useEffect(() => {
    const t = setTimeout(() => setSearch(typed), 350);
    return () => clearTimeout(t);
  }, [typed]);

  useEffect(() => {
    api.asanaCategories().then((r) => setCategories(r.data)).catch(() => undefined); // chips are optional
  }, []);

  const load = useCallback(async (mode: 'first' | 'refresh') => {
    const id = ++latest.current;
    if (mode === 'refresh') setRefreshing(true);
    else setLoading(true);
    setError(null);
    try {
      const page = await api.asanas(asanaQuery(filter, search, PAGE, 0));
      if (id !== latest.current) return;
      setItems(page.data);
      setMeta({ total: page.meta.total, free: page.meta.free });
    } catch (e) {
      if (id !== latest.current) return;
      setError(e instanceof ApiError ? e.message : 'Something went wrong. Please try again.');
    } finally {
      if (id === latest.current) {
        setLoading(false);
        setRefreshing(false);
      }
    }
  }, [filter, search]);

  useEffect(() => {
    load('first');
  }, [load]);

  async function loadMore() {
    if (loading || loadingMore || refreshing || items.length >= meta.total) return;
    const id = latest.current;
    setLoadingMore(true);
    try {
      const page = await api.asanas(asanaQuery(filter, search, PAGE, items.length));
      if (id === latest.current) setItems((old) => [...old, ...page.data]);
    } catch {
      /* the next scroll will try again */
    } finally {
      setLoadingMore(false);
    }
  }

  const chips = [ALL, FREE, ...categories.map((c) => c.name)];

  return (
    <SafeAreaView edges={['top']} style={{ flex: 1, backgroundColor: colors.cream }}>
      <View style={{ paddingHorizontal: space.xl, paddingTop: space.lg }}>
        <AppText variant="title">Asanas</AppText>
        <AppText variant="small" style={{ marginTop: 2, fontSize: 14 }}>{loading && !items.length ? ' ' : countLine(meta.total, meta.free)}</AppText>

        <View style={styles.search}>
          <Ionicons name="search" size={20} color={colors.sage} />
          <TextInput
            value={typed}
            onChangeText={setTyped}
            placeholder="Search poses"
            placeholderTextColor={colors.lock}
            autoCapitalize="none"
            autoCorrect={false}
            returnKeyType="search"
            style={styles.searchInput}
            accessibilityLabel="Search poses"
          />
          {!!typed && (
            <Pressable onPress={() => setTyped('')} hitSlop={10} accessibilityLabel="Clear search">
              <Ionicons name="close-circle" size={20} color={colors.lock} />
            </Pressable>
          )}
        </View>

        <FlatList
          horizontal
          data={chips}
          keyExtractor={(c) => c}
          showsHorizontalScrollIndicator={false}
          style={{ marginHorizontal: -space.xl, flexGrow: 0 }}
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
          <AppText variant="heading" style={{ textAlign: 'center' }}>Could not load the poses</AppText>
          <AppText style={{ textAlign: 'center', opacity: 0.7, marginVertical: space.md }}>{error}</AppText>
          <Button title="Try again" onPress={() => load('first')} style={{ alignSelf: 'stretch' }} />
        </View>
      ) : (
        <FlatList
          data={items}
          keyExtractor={(a) => String(a.id)}
          numColumns={2}
          columnWrapperStyle={{ gap: space.md }}
          contentContainerStyle={{ padding: space.xl, paddingTop: space.sm, gap: space.md, flexGrow: 1 }}
          showsVerticalScrollIndicator={false}
          onEndReached={loadMore}
          onEndReachedThreshold={0.4}
          refreshControl={<RefreshControl refreshing={refreshing} onRefresh={() => load('refresh')} tintColor={colors.sage} />}
          ListEmptyComponent={
            <View style={styles.center}>
              <Text style={{ fontSize: 40 }}>🧘</Text>
              <AppText variant="heading" style={{ marginTop: space.md }}>No poses found</AppText>
              <AppText style={{ opacity: 0.7, marginTop: 4, textAlign: 'center' }}>Try another word or filter.</AppText>
            </View>
          }
          ListFooterComponent={loadingMore ? <ActivityIndicator color={colors.sage} style={{ marginVertical: space.lg }} /> : undefined}
          renderItem={({ item }) => (
            <AsanaTile item={item} onPress={() => (item.locked ? setPro(true) : router.push(`/asana/${item.id}`))} />
          )}
        />
      )}

      <ProNotice visible={pro} title="This is a Pro asana" text="Upgrade to unlock every asana with step-by-step pictures, plus live classes and videos." onClose={() => setPro(false)} />
    </SafeAreaView>
  );
}

function AsanaTile({ item, onPress }: { item: AsanaItem; onPress: () => void }) {
  return (
    <Pressable onPress={onPress} style={({ pressed }) => [styles.tile, pressed && { transform: [{ scale: 0.98 }] }]} accessibilityRole="button" accessibilityLabel={`${item.name}${item.locked ? ', Pro' : ''}`}>
      <View style={[styles.pic, item.locked && { backgroundColor: '#E4E7E5' }]}>
        <PoseArt name={item.name} size={92} imageUri={item.cover_image} dim={item.locked} fill />
        {item.locked && (
          <View style={styles.lock}><Ionicons name="lock-closed" size={14} color={colors.ink} /></View>
        )}
      </View>
      <Text style={styles.name} numberOfLines={1}>{item.name}</Text>
      <Text style={styles.sanskrit} numberOfLines={1}>{item.sanskrit_name || ' '}</Text>
      <View style={{ flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' }}>
        <Text style={styles.meta} numberOfLines={1}>{item.level_label} · {item.duration_text}</Text>
        <Badge plan={item.access} />
      </View>
    </Pressable>
  );
}

const styles = StyleSheet.create({
  search: { flexDirection: 'row', alignItems: 'center', gap: 10, backgroundColor: colors.white, borderWidth: 2, borderColor: colors.mist, borderRadius: radius.pill, paddingHorizontal: 16, marginTop: space.lg, height: 50 },
  searchInput: { flex: 1, fontFamily: fonts.semi, fontSize: 16, color: colors.ink, height: 46, ...(Platform.OS === 'web' ? ({ outlineStyle: 'none' } as object) : {}) },
  chip: { backgroundColor: colors.white, borderRadius: radius.pill, paddingHorizontal: 16, paddingVertical: 9, ...shadow },
  center: { flex: 1, alignItems: 'center', justifyContent: 'center', padding: space.xxl },
  tile: { flex: 1, backgroundColor: colors.white, borderRadius: radius.card, padding: 10, ...shadow, maxWidth: '50%' },
  pic: { height: 126, borderRadius: 15, backgroundColor: colors.mist, alignItems: 'center', justifyContent: 'center', overflow: 'hidden' },
  lock: { position: 'absolute', top: 8, right: 8, width: 30, height: 30, borderRadius: 15, backgroundColor: colors.saffron, alignItems: 'center', justifyContent: 'center' },
  name: { fontFamily: fonts.heading, fontSize: 15, color: colors.ink, marginTop: 10, marginHorizontal: 2 },
  sanskrit: { fontFamily: fonts.semi, fontStyle: 'italic', fontSize: 12, color: colors.ink, opacity: 0.6, marginHorizontal: 2, marginBottom: 8 },
  meta: { fontFamily: fonts.bold, fontSize: 12, color: colors.ink, flex: 1, marginHorizontal: 2 },
});
