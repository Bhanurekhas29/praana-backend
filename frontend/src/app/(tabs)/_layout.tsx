import { Ionicons } from '@expo/vector-icons';
import { Tabs } from 'expo-router';
import type { ColorValue } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { colors, fonts } from '@/theme';

type IconName = React.ComponentProps<typeof Ionicons>['name'];

const tab = (title: string, icon: IconName, iconActive: IconName) => ({
  title,
  tabBarIcon: ({ color, focused }: { color: ColorValue; focused: boolean }) => <Ionicons name={focused ? iconActive : icon} size={24} color={color as string} />,
});

export default function TabsLayout() {
  // A fixed bar height ignores the phone's own bottom bar (3-button or gesture navigation), which then covers the menu.
  // So the safe-area space is added on top of the bar's own height.
  const bottom = useSafeAreaInsets().bottom;
  return (
    <Tabs
      screenOptions={{
        headerShown: false,
        tabBarActiveTintColor: colors.forest,
        tabBarInactiveTintColor: colors.lock,
        tabBarLabelStyle: { fontFamily: fonts.extra, fontSize: 11 },
        tabBarStyle: { backgroundColor: colors.white, borderTopWidth: 0, elevation: 8, shadowColor: '#1F3A3D', shadowOpacity: 0.08, shadowRadius: 12, height: 58 + Math.max(bottom, 8), paddingTop: 6, paddingBottom: Math.max(bottom, 8) },
        sceneStyle: { backgroundColor: colors.cream },
      }}
    >
      <Tabs.Screen name="index" options={tab('Home', 'home-outline', 'home')} />
      <Tabs.Screen name="asanas" options={tab('Asanas', 'body-outline', 'body')} />
      <Tabs.Screen name="live" options={tab('Live', 'videocam-outline', 'videocam')} />
      <Tabs.Screen name="videos" options={tab('Videos', 'play-circle-outline', 'play-circle')} />
      <Tabs.Screen name="profile" options={tab('Profile', 'person-outline', 'person')} />
    </Tabs>
  );
}
