import { Ionicons } from '@expo/vector-icons';
import { useCallback, useEffect, useRef, useState } from 'react';
import { FlatList, Image, Modal, Platform, Pressable, StyleSheet, Text, View, type LayoutChangeEvent, type NativeScrollEvent, type NativeSyntheticEvent } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

import type { Photo } from '@/api';
import { clampIndex, counter, pageAt } from '@/lib/gallery';
import { colors, fonts, radius } from '@/theme';

import { tint } from './video';

/** A dark full-screen viewer. Swipe sideways, or use the arrows (and the arrow keys in a browser). */
export function PhotoViewer({ photos, startIndex, onClose, onNearEnd }: { photos: Photo[]; startIndex: number; onClose: () => void; onNearEnd?: () => void }) {
  const [box, setBox] = useState({ w: 0, h: 0 });
  const width = box.w;
  const [index, setIndex] = useState(clampIndex(startIndex, photos.length));
  const list = useRef<FlatList<Photo>>(null);

  const go = useCallback((to: number) => {
    const next = clampIndex(to, photos.length);
    setIndex(next);
    list.current?.scrollToIndex({ index: next, animated: true });
  }, [photos.length]);

  // when more photos load, and the member is near the end, ask for more
  useEffect(() => {
    if (index >= photos.length - 3) onNearEnd?.();
  }, [index, photos.length, onNearEnd]);

  // arrow keys and Escape in a browser
  useEffect(() => {
    if (Platform.OS !== 'web') return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'ArrowRight') go(index + 1);
      else if (e.key === 'ArrowLeft') go(index - 1);
      else if (e.key === 'Escape') onClose();
    };
    document.addEventListener('keydown', onKey);
    return () => document.removeEventListener('keydown', onKey);
  }, [go, index, onClose]);

  const onLayout = (e: LayoutChangeEvent) => setBox({ w: e.nativeEvent.layout.width, h: e.nativeEvent.layout.height });
  const onEnd = (e: NativeSyntheticEvent<NativeScrollEvent>) => setIndex(pageAt(e.nativeEvent.contentOffset.x, width, photos.length));
  const current = photos[index];

  return (
    <Modal visible transparent={false} animationType="fade" onRequestClose={onClose} statusBarTranslucent>
      <SafeAreaView style={styles.page}>
        <View style={styles.top}>
          <Pressable onPress={onClose} style={styles.round} accessibilityRole="button" accessibilityLabel="Close"><Ionicons name="close" size={22} color={colors.white} /></Pressable>
          <View style={styles.count}><Text style={{ fontFamily: fonts.bold, fontSize: 14, color: colors.white }}>{counter(index, photos.length)}</Text></View>
        </View>

        <View style={{ flex: 1 }} onLayout={onLayout}>
          {width > 0 && box.h > 0 && (
            <FlatList
              ref={list}
              data={photos}
              horizontal
              pagingEnabled
              showsHorizontalScrollIndicator={false}
              style={{ flex: 1 }}
              keyExtractor={(p) => String(p.id)}
              initialScrollIndex={clampIndex(startIndex, photos.length)}
              getItemLayout={(_, i) => ({ length: width, offset: width * i, index: i })}
              onMomentumScrollEnd={onEnd}
              renderItem={({ item }) => (
                <View style={{ width, height: box.h, padding: 14 }}>
                  <View style={[styles.frame, { backgroundColor: tint(item.album_id) }]}>
                    {item.image ? (
                      <Image source={{ uri: item.image }} style={StyleSheet.absoluteFill} resizeMode="contain" accessibilityLabel={item.caption} />
                    ) : (
                      <Ionicons name="image-outline" size={72} color="rgba(255,255,255,0.6)" />
                    )}
                  </View>
                </View>
              )}
            />
          )}

          {index > 0 && (
            <Pressable onPress={() => go(index - 1)} style={[styles.arrow, { left: 18 }]} accessibilityRole="button" accessibilityLabel="Previous photo">
              <Ionicons name="chevron-back" size={24} color={colors.white} />
            </Pressable>
          )}
          {index < photos.length - 1 && (
            <Pressable onPress={() => go(index + 1)} style={[styles.arrow, { right: 18 }]} accessibilityRole="button" accessibilityLabel="Next photo">
              <Ionicons name="chevron-forward" size={24} color={colors.white} />
            </Pressable>
          )}
        </View>

        <View style={styles.bottom}>
          <Text style={styles.caption} numberOfLines={2}>{current?.caption}</Text>
          <Text style={styles.album}>{current?.album}</Text>
        </View>
      </SafeAreaView>
    </Modal>
  );
}

const styles = StyleSheet.create({
  page: { flex: 1, backgroundColor: '#10201f' },
  top: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', padding: 18, paddingBottom: 8 },
  round: { width: 42, height: 42, borderRadius: 21, backgroundColor: 'rgba(255,255,255,0.12)', alignItems: 'center', justifyContent: 'center' },
  count: { backgroundColor: 'rgba(255,255,255,0.12)', borderRadius: radius.pill, paddingHorizontal: 14, paddingVertical: 7 },
  frame: { flex: 1, borderRadius: 26, overflow: 'hidden', alignItems: 'center', justifyContent: 'center' },
  arrow: { position: 'absolute', top: '50%', marginTop: -22, width: 44, height: 44, borderRadius: 22, backgroundColor: 'rgba(0,0,0,0.35)', alignItems: 'center', justifyContent: 'center' },
  bottom: { padding: 22, paddingTop: 12, paddingBottom: 30 },
  caption: { fontFamily: fonts.heading, fontSize: 18, color: colors.white },
  album: { fontFamily: fonts.semi, fontSize: 13.5, color: colors.white, opacity: 0.7, marginTop: 3 },
});
