import { Ionicons } from '@expo/vector-icons';
import { View } from 'react-native';

import { colors } from '@/theme';

import { AppText, Screen } from './ui';

type IconName = React.ComponentProps<typeof Ionicons>['name'];

/** Stand-in for a screen that is built in a later step. */
export function ComingNext({ title, text, icon }: { title: string; text: string; icon: IconName }) {
  return (
    <Screen scroll={false} style={{ justifyContent: 'center', alignItems: 'center' }}>
      <View style={{ width: 84, height: 84, borderRadius: 42, backgroundColor: colors.mist, alignItems: 'center', justifyContent: 'center', marginBottom: 18 }}>
        <Ionicons name={icon} size={38} color={colors.forest} />
      </View>
      <AppText variant="title" style={{ textAlign: 'center' }}>{title}</AppText>
      <AppText style={{ textAlign: 'center', opacity: 0.7, marginTop: 8, maxWidth: 320 }}>{text}</AppText>
    </Screen>
  );
}
