import { useRouter } from 'expo-router';
import { Modal, Pressable, StyleSheet, Text, View } from 'react-native';

import { colors, radius } from '@/theme';

import { AppText, Button } from './ui';

/** A small pop-up. (Alert.alert does not work in a web browser, so the app uses this instead.) */
export function Notice({
  visible, title, text, buttonLabel = 'OK', secondLabel, onSecond, onClose, crown,
}: {
  visible: boolean; title: string; text: string; buttonLabel?: string; secondLabel?: string;
  onSecond?: () => void; onClose: () => void; crown?: boolean;
}) {
  return (
    <Modal visible={visible} transparent animationType="fade" onRequestClose={onClose}>
      <Pressable style={styles.shade} onPress={onClose}>
        <Pressable style={styles.sheet} onPress={() => undefined}>
          {crown && (
            <View style={styles.crown}>
              <Text style={{ fontSize: 28 }}>👑</Text>
            </View>
          )}
          <AppText variant="heading" style={{ textAlign: 'center', fontSize: 21 }}>{title}</AppText>
          <AppText style={{ textAlign: 'center', opacity: 0.75, marginTop: 8, marginBottom: 20 }}>{text}</AppText>
          {secondLabel ? <Button title={secondLabel} onPress={() => { onClose(); onSecond?.(); }} style={{ marginBottom: 8 }} /> : null}
          <Button title={buttonLabel} variant={secondLabel ? 'ghost' : 'primary'} onPress={onClose} />
        </Pressable>
      </Pressable>
    </Modal>
  );
}

/** The "this is Pro" pop-up. It has a button that opens the Plans screen. */
export function ProNotice({ title, text, buttonLabel = 'Maybe later', visible, onClose }: { title: string; text: string; buttonLabel?: string; visible: boolean; onClose: () => void }) {
  const router = useRouter();
  return <Notice visible={visible} crown title={title} text={text} buttonLabel={buttonLabel} secondLabel="See Pro plans" onSecond={() => router.push('/plans')} onClose={onClose} />;
}

const styles = StyleSheet.create({
  shade: { flex: 1, backgroundColor: 'rgba(31,58,61,0.5)', justifyContent: 'center', padding: 24 },
  sheet: { backgroundColor: colors.cream, borderRadius: radius.card + 6, padding: 24, maxWidth: 420, width: '100%', alignSelf: 'center' },
  crown: { width: 64, height: 64, borderRadius: 32, backgroundColor: colors.saffron, alignSelf: 'center', alignItems: 'center', justifyContent: 'center', marginBottom: 12 },
});

export const proNotice = {
  title: 'This is a Pro feature',
  text: 'Upgrade to unlock all asanas, live classes, videos and downloads.',
};

