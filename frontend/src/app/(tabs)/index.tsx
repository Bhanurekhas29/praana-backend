import { useRouter } from 'expo-router';
import { useState } from 'react';
import { RefreshControl, ScrollView, Text, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

import { api } from '@/api';
import { useAuth } from '@/auth/AuthContext';
import { AsanaCard, ClassList, PhotoRow, SectionHeader, StreakCard, VideoCard } from '@/components/home';
import { ProNotice, proNotice } from '@/components/Notice';
import { AppText, Badge, ErrorState, Loading } from '@/components/ui';
import { useAsync } from '@/hooks/useAsync';
import { greeting } from '@/lib/format';
import { colors, fonts, space } from '@/theme';

export default function Home() {
  const router = useRouter();
  const { user } = useAuth();
  const { data, error, loading, refreshing, reload, refresh } = useAsync(api.home);
  const [pro, setPro] = useState(false);

  if (loading) return <Loading />;
  if (error || !data) return <ErrorState message={error?.message ?? 'Could not load your home screen.'} onRetry={reload} />;

  const initial = (data.user.first_name || user?.name || '?')[0].toUpperCase();

  return (
    <SafeAreaView edges={['top']} style={{ flex: 1, backgroundColor: colors.cream }}>
      <ScrollView
        contentContainerStyle={{ padding: space.xl, paddingBottom: 32 }}
        showsVerticalScrollIndicator={false}
        refreshControl={<RefreshControl refreshing={refreshing} onRefresh={refresh} tintColor={colors.sage} />}
      >
        {/* header */}
        <View style={{ flexDirection: 'row', alignItems: 'center', gap: 12 }}>
          <View style={{ width: 46, height: 46, borderRadius: 23, backgroundColor: colors.sage, alignItems: 'center', justifyContent: 'center' }}>
            <Text style={{ fontFamily: fonts.heading, fontSize: 19, color: colors.white }}>{initial}</Text>
          </View>
          <View style={{ flex: 1 }}>
            <AppText variant="small">{greeting()}</AppText>
            <AppText variant="heading" style={{ fontSize: 19 }} numberOfLines={1}>{data.user.first_name || 'Friend'}</AppText>
          </View>
          <Badge plan={data.plan} />
        </View>

        <View style={{ marginTop: space.xl }}>
          <StreakCard streak={data.streak} />
        </View>

        <SectionHeader title="Live classes" onSeeAll={() => router.push('/live')} />
        <ScrollView horizontal showsHorizontalScrollIndicator={false} style={{ marginHorizontal: -space.xl }} contentContainerStyle={{ paddingHorizontal: space.xl }}>
          <ClassList items={data.live_classes} onLocked={() => setPro(true)} />
        </ScrollView>

        <SectionHeader title="Popular asanas" onSeeAll={() => router.push('/asanas')} />
        <ScrollView horizontal showsHorizontalScrollIndicator={false} style={{ marginHorizontal: -space.xl }} contentContainerStyle={{ paddingHorizontal: space.xl, gap: space.md, paddingBottom: 6 }}>
          {data.asanas.map((a) => (
            <AsanaCard key={a.id} item={a} onPress={() => (a.locked ? setPro(true) : router.push(`/asana/${a.id}`))} />
          ))}
        </ScrollView>

        <SectionHeader title="Videos for you" onSeeAll={() => router.push('/videos')} />
        <ScrollView horizontal showsHorizontalScrollIndicator={false} style={{ marginHorizontal: -space.xl }} contentContainerStyle={{ paddingHorizontal: space.xl, gap: space.md }}>
          {data.videos.map((v) => (
            <VideoCard key={v.id} item={v} onPress={() => (v.locked ? setPro(true) : router.push(`/video/${v.id}`))} />
          ))}
        </ScrollView>

        {data.photos.length > 0 && (
          <>
            <SectionHeader title="Gallery" onSeeAll={() => router.push('/gallery')} />
            <PhotoRow photos={data.photos} onPress={() => router.push('/gallery')} />
          </>
        )}
      </ScrollView>

      <ProNotice visible={pro} {...proNotice} onClose={() => setPro(false)} />
    </SafeAreaView>
  );
}
