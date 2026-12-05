import { Ionicons } from '@expo/vector-icons';
import { useRouter } from 'expo-router';
import { useCallback, useEffect, useState } from 'react';
import { Pressable, ScrollView, Text, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

import { api, ApiError, type PaymentRow } from '@/api';
import { AppText, Card, ErrorState, Loading } from '@/components/ui';
import { dateOf } from '@/lib/format';
import { formatMoney, receiptStatus } from '@/lib/plans';
import { colors, fonts, shadow, space } from '@/theme';

export default function Payments() {
  const router = useRouter();
  const back = () => (router.canGoBack() ? router.back() : router.replace('/'));
  const [rows, setRows] = useState<PaymentRow[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setError(null);
    try {
      setRows((await api.payments()).data);
    } catch (e) {
      setError(e instanceof ApiError && e.code === 'network' ? 'No connection. Check your internet and try again.' : 'Could not load your payments. Please try again.');
    }
  }, []);

  useEffect(() => { load(); }, [load]);

  return (
    <SafeAreaView edges={['top']} style={{ flex: 1, backgroundColor: colors.cream }}>
      <View style={{ flexDirection: 'row', alignItems: 'center', gap: 12, paddingHorizontal: space.xl, paddingTop: space.md, paddingBottom: space.md }}>
        <Pressable onPress={back} style={{ width: 42, height: 42, borderRadius: 21, backgroundColor: colors.white, alignItems: 'center', justifyContent: 'center', ...shadow }} accessibilityRole="button" accessibilityLabel="Back">
          <Ionicons name="chevron-back" size={24} color={colors.forest} />
        </Pressable>
        <AppText variant="title" style={{ fontSize: 24 }} accessibilityRole="header">Payment history</AppText>
      </View>

      {error && !rows ? <ErrorState message={error} onRetry={load} /> : !rows ? <Loading /> : (
        <ScrollView contentContainerStyle={{ padding: space.xl, paddingTop: space.sm, paddingBottom: 48 }} showsVerticalScrollIndicator={false}>
          {rows.length === 0 ? (
            <View style={{ alignItems: 'center', paddingVertical: 60, gap: 8 }}>
              <Ionicons name="receipt-outline" size={44} color={colors.sage} />
              <AppText variant="heading" style={{ fontSize: 18 }}>No payments yet</AppText>
              <AppText variant="small" style={{ textAlign: 'center' }}>When you pay for a Pro plan, your receipt appears here.</AppText>
            </View>
          ) : rows.map((r) => (
            <Card key={r.order_id} style={{ marginBottom: space.md }}>
              <View style={{ flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' }}>
                <Text style={{ fontFamily: fonts.heading, fontSize: 16, color: colors.ink }}>Pro {r.plan}</Text>
                <Text style={{ fontFamily: fonts.heading, fontSize: 16, color: colors.ink }}>{formatMoney(r.amount, r.currency)}</Text>
              </View>
              <View style={{ flexDirection: 'row', justifyContent: 'space-between', marginTop: 4 }}>
                <AppText variant="small">{dateOf(r.paid_at ?? r.created_at)}</AppText>
                <Text style={{ fontFamily: fonts.bold, fontSize: 13, color: r.status === 'paid' ? colors.sage : colors.error }}>{receiptStatus(r.status)}</Text>
              </View>
              <AppText variant="small" style={{ marginTop: 6, fontSize: 11, opacity: 0.5 }}>Order {r.order_id}</AppText>
            </Card>
          ))}
        </ScrollView>
      )}
    </SafeAreaView>
  );
}
