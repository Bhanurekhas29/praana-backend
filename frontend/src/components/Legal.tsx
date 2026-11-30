import { Ionicons } from '@expo/vector-icons';
import { useRouter } from 'expo-router';
import { Pressable, ScrollView, Text, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

import { LEGAL_UPDATED, type LegalDoc } from '@/lib/legal';
import { colors, fonts, shadow, space } from '@/theme';

import { AppText, LinkText } from './ui';

/** One legal page: back arrow, date, numbered sections, and a link to the other page. */
export function LegalScreen({ doc, other }: { doc: LegalDoc; other: { label: string; href: '/terms' | '/privacy' } }) {
  const router = useRouter();
  // opened from a link inside the app -> go back; opened directly (no history) -> go to the start screen
  const back = () => (router.canGoBack() ? router.back() : router.replace('/'));

  return (
    <SafeAreaView edges={['top']} style={{ flex: 1, backgroundColor: colors.cream }}>
      <View style={{ flexDirection: 'row', alignItems: 'center', gap: 12, paddingHorizontal: space.xl, paddingTop: space.md, paddingBottom: space.md }}>
        <Pressable onPress={back} style={{ width: 42, height: 42, borderRadius: 21, backgroundColor: colors.white, alignItems: 'center', justifyContent: 'center', ...shadow }} accessibilityRole="button" accessibilityLabel="Back">
          <Ionicons name="chevron-back" size={24} color={colors.forest} />
        </Pressable>
        <View style={{ flex: 1 }}>
          <AppText variant="title" style={{ fontSize: 24 }} accessibilityRole="header">{doc.title}</AppText>
          <AppText variant="small" style={{ fontSize: 13 }}>Last updated {LEGAL_UPDATED}</AppText>
        </View>
      </View>

      <ScrollView contentContainerStyle={{ padding: space.xl, paddingTop: space.sm, paddingBottom: 48 }} showsVerticalScrollIndicator={false}>
        <AppText style={{ lineHeight: 22, marginBottom: space.md }}>{doc.intro}</AppText>

        {doc.sections.map((s, i) => (
          <View key={s.title} style={{ marginTop: space.lg }}>
            <Text style={{ fontFamily: fonts.heading, fontSize: 17, color: colors.forest, marginBottom: 6 }}>{i + 1}. {s.title}</Text>
            {s.body.map((line, j) =>
              line.startsWith('- ') ? (
                <View key={j} style={{ flexDirection: 'row', gap: 8, marginBottom: 4, paddingRight: 8 }}>
                  <Text style={{ color: colors.sage, fontFamily: fonts.bold, lineHeight: 22 }}>•</Text>
                  <AppText style={{ flex: 1, lineHeight: 22 }}>{line.slice(2)}</AppText>
                </View>
              ) : (
                <AppText key={j} style={{ lineHeight: 22, marginBottom: 8 }}>{line}</AppText>
              ),
            )}
          </View>
        ))}

        <View style={{ marginTop: space.xxl, paddingTop: space.lg, borderTopWidth: 1, borderTopColor: '#E9E0D0', alignItems: 'center', gap: 10 }}>
          <AppText variant="small">Also read our</AppText>
          <LinkText onPress={() => router.replace(other.href)}>{other.label}</LinkText>
        </View>
      </ScrollView>
    </SafeAreaView>
  );
}
