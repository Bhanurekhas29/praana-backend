import { useFocusEffect, useRouter } from 'expo-router';
import { useCallback, useRef, useState } from 'react';
import { Pressable, RefreshControl, ScrollView, Text, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

import { api, ApiError, type BadgeItem, type Stats, type UserSettings } from '@/api';
import { useAuth } from '@/auth/AuthContext';
import { DeleteAccount } from '@/components/DeleteAccount';
import { EditProfile } from '@/components/EditProfile';
import { Notice } from '@/components/Notice';
import { BadgeRow, MenuCard, MenuRow, PlanPanel, ProfileHero, SectionTitle, StatsCard, Toggle } from '@/components/profile';
import { AppText, ErrorBanner, SuccessBanner } from '@/components/ui';
import { normalizeTime, REMINDER_TIMES, timeLabel } from '@/lib/profile';
import { colors, fonts, radius, space } from '@/theme';

export default function Profile() {
  const router = useRouter();
  const { user, signOut, setMember } = useAuth();

  const [stats, setStats] = useState<Stats | null>(null);
  const [badges, setBadges] = useState<BadgeItem[]>([]);
  const [settings, setSettings] = useState<UserSettings | null>(null);
  const [favCount, setFavCount] = useState<number | null>(null);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [refreshing, setRefreshing] = useState(false);

  const [editing, setEditing] = useState(false);
  const [saved, setSaved] = useState<string | null>(null);
  const [settingsError, setSettingsError] = useState<string | null>(null);
  const [askLogout, setAskLogout] = useState(false);
  const [loggingOut, setLoggingOut] = useState(false);
  const [about, setAbout] = useState(false);
  const [deleting, setDeleting] = useState(false);
  const latest = useRef(0);

  // Reload every time the Profile tab is opened, so a pose finished a minute ago shows up.
  const load = useCallback(async () => {
    const id = ++latest.current;
    setLoadError(null);
    const [s, b, st, f] = await Promise.allSettled([api.stats(), api.badges(), api.settings(), api.favorites()]);
    if (id !== latest.current) return;
    if (s.status === 'fulfilled') setStats(s.value);
    if (b.status === 'fulfilled') setBadges(b.value.data);
    if (st.status === 'fulfilled') setSettings({ ...st.value, daily_reminder_time: normalizeTime(st.value.daily_reminder_time) });
    if (f.status === 'fulfilled') setFavCount(f.value.asanas.length + f.value.videos.length);
    if ([s, b, st, f].every((r) => r.status === 'rejected')) {
      const reason = (s as PromiseRejectedResult).reason;
      setLoadError(reason instanceof ApiError && reason.code === 'network' ? 'No connection. Pull down to try again.' : 'Could not load your stats. Pull down to try again.');
    }
  }, []);

  useFocusEffect(useCallback(() => { load(); }, [load]));

  async function refresh() {
    setRefreshing(true);
    await load();
    setRefreshing(false);
  }

  /** Switches react at once; if the server says no, they go back. */
  async function change(patch: Partial<UserSettings>) {
    if (!settings) return;
    const before = settings;
    setSettings({ ...settings, ...patch });
    setSettingsError(null);
    try {
      const fresh = await api.updateSettings(patch);
      setSettings({ ...fresh, daily_reminder_time: normalizeTime(fresh.daily_reminder_time) });
    } catch (e) {
      setSettings(before);
      setSettingsError(e instanceof ApiError && e.code === 'network' ? 'No connection. Your change was not saved.' : 'Could not save this setting. Please try again.');
    }
  }

  async function logout() {
    setLoggingOut(true);
    await signOut();
  }

  if (!user) return null;

  return (
    <SafeAreaView edges={['top']} style={{ flex: 1, backgroundColor: '#4E8272' }}>
      <View style={{ flex: 1, backgroundColor: colors.cream }}>
        <ScrollView
          showsVerticalScrollIndicator={false}
          contentContainerStyle={{ paddingBottom: 40 }}
          refreshControl={<RefreshControl refreshing={refreshing} onRefresh={refresh} tintColor={colors.sage} />}
        >
          <ProfileHero user={user} onEdit={() => { setSaved(null); setEditing(true); }} />

          <View style={{ paddingHorizontal: space.xl, marginTop: -26 }}>
            <SuccessBanner message={saved} />
            <ErrorBanner message={loadError} />
            {stats && <StatsCard stats={stats} />}
            <PlanPanel user={user} onPress={() => router.push('/plans')} />

            {badges.length > 0 && (
              <>
                <SectionTitle title="Achievements" note={`${badges.filter((b) => b.earned).length} of ${badges.length}`} />
                <BadgeRow badges={badges} />
              </>
            )}

            <SectionTitle title="Account" />
            <ErrorBanner message={settingsError} />
            <MenuCard>
              <MenuRow
                icon="heart-outline"
                title="My favourites"
                subtitle={favCount === null ? 'Saved videos and poses' : favCount === 0 ? 'Nothing saved yet' : `${favCount} saved`}
                onPress={() => router.push('/favorites')}
                right="arrow"
              />
              <MenuRow
                icon="notifications-outline"
                title="Class reminders"
                subtitle="Notify me before live classes"
                right={settings ? <Toggle label="Class reminders" value={settings.class_reminders} onChange={(v) => change({ class_reminders: v })} /> : undefined}
              />
              <MenuRow
                icon="time-outline"
                title="Daily practice reminder"
                subtitle={settings ? (settings.daily_reminder ? `Every day at ${timeLabel(settings.daily_reminder_time)}` : 'Off') : undefined}
                right={settings ? <Toggle label="Daily practice reminder" value={settings.daily_reminder} onChange={(v) => change({ daily_reminder: v })} /> : undefined}
                last={!settings?.daily_reminder}
              />
              {settings?.daily_reminder && (
                <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: 8, padding: 14, paddingTop: 4 }}>
                  {REMINDER_TIMES.map((t) => {
                    const on = settings.daily_reminder_time === t;
                    return (
                      <Pressable key={t} onPress={() => change({ daily_reminder_time: t })} accessibilityRole="radio" accessibilityState={{ selected: on }}
                        style={{ backgroundColor: on ? colors.sage : colors.mist, borderRadius: radius.pill, paddingHorizontal: 12, paddingVertical: 7 }}>
                        <Text style={{ fontFamily: fonts.bold, fontSize: 13, color: on ? colors.white : colors.forest }}>{timeLabel(t)}</Text>
                      </Pressable>
                    );
                  })}
                </View>
              )}
            </MenuCard>

            <SectionTitle title="Support" />
            <MenuCard>
              <MenuRow icon="help-buoy-outline" title="Help & support" subtitle="Questions, or write to us" onPress={() => router.push('/help')} right="arrow" />
              <MenuRow icon="receipt-outline" title="Payment history" onPress={() => router.push('/payments')} right="arrow" />
              <MenuRow icon="information-circle-outline" title="About Praana" onPress={() => setAbout(true)} right="arrow" />
              <MenuRow icon="document-text-outline" title="Terms & Conditions" onPress={() => router.push('/terms')} right="arrow" />
              <MenuRow icon="shield-checkmark-outline" title="Privacy Policy" onPress={() => router.push('/privacy')} right="arrow" />
              <MenuRow icon="trash-outline" title="Delete account" subtitle="Remove your account and data" danger onPress={() => setDeleting(true)} />
              <MenuRow icon="log-out-outline" title="Log out" danger last onPress={() => setAskLogout(true)} />
            </MenuCard>

            <AppText variant="small" style={{ textAlign: 'center', marginTop: space.xl, opacity: 0.5 }}>Praana · Demo version 1.0</AppText>
          </View>
        </ScrollView>
      </View>

      {editing && (
        <EditProfile
          user={user}
          onClose={() => setEditing(false)}
          onSaved={(u) => { setMember(u); setEditing(false); setSaved('Profile updated.'); }}
        />
      )}

      {deleting && <DeleteAccount onClose={() => setDeleting(false)} />}

      <Notice
        visible={askLogout}
        title="Log out?"
        text="You can log back in anytime with your email and password."
        secondLabel={loggingOut ? 'Logging out...' : 'Log out'}
        onSecond={logout}
        buttonLabel="Stay logged in"
        onClose={() => setAskLogout(false)}
      />
      <Notice
        visible={about}
        title="Praana"
        text="Breathe. Move. Be well. A yoga and wellness app with live classes, guided asanas and videos. This is a demo version."
        onClose={() => setAbout(false)}
      />
    </SafeAreaView>
  );
}
