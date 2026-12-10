import { useMemo, useState } from 'react';
import { Modal, ScrollView, StyleSheet, useWindowDimensions, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import Svg, { Path, Rect } from 'react-native-svg';
import { Button } from '../components/Button';
import { Card } from '../components/Card';
import { FormMessage } from '../components/FormMessage';
import { Typography } from '../components/Typography';
import { spacing } from '../theme/tokens';
import { isProfileUsername } from './profileLinks';
import { encodeProfileQr } from './profileQr';
import { ProfileShareFeedback, useProfileShare } from './ProfileShare';

export function StudentProfileCard({ username }: { username: string }) {
  const valid = isProfileUsername(username);
  const [showQr, setShowQr] = useState(false);
  const sharing = useProfileShare(username);

  return (
    <Card style={styles.fields}>
      <Typography variant="section" accessibilityRole="header">Мой профиль</Typography>
      <Typography>{username}</Typography>
      <View style={styles.actions}>
        <Button label="Скопировать ссылку" disabled={!valid} onPress={sharing.copy} />
        <Button label="Показать QR" variant="primary" disabled={!valid} onPress={() => setShowQr(true)} />
        <Button label="Поделиться" variant="quiet" disabled={!valid} onPress={sharing.share} />
      </View>
      <ProfileShareFeedback url={sharing.url} feedback={sharing.feedback} />
      {!valid && <FormMessage message="Для этого имени нельзя создать ссылку. Проверь имя в настройках профиля." />}
      {showQr && <ProfileQrDialog username={username} close={() => setShowQr(false)} />}
    </Card>
  );
}

function ProfileQrDialog({ username, close }: { username: string; close: () => void }) {
  const { url, copy, feedback } = useProfileShare(username);
  const { width } = useWindowDimensions();
  const { extent, path } = useMemo(() => encodeProfileQr(url), [url]);
  const size = extent * Math.max(1, Math.floor(Math.min(288, width - 72) / extent));

  return (
    <Modal visible transparent animationType="fade" onRequestClose={close}>
      <SafeAreaView style={styles.overlay}>
        <ScrollView contentContainerStyle={styles.center}>
          <Card accessibilityViewIsModal style={styles.dialog}>
            <Typography variant="heading" accessibilityRole="header">QR-код профиля</Typography>
            <Typography variant="section">{username}</Typography>
            <View style={styles.qr} accessibilityRole="image" accessibilityLabel="QR-код ссылки на профиль">
              <Svg width={size} height={size} viewBox={`0 0 ${extent} ${extent}`} aria-hidden>
                <Rect width={extent} height={extent} fill="#ffffff" />
                <Path fill="#000000" d={path} />
              </Svg>
            </View>
            <Typography variant="caption" tone="muted">Покажите QR-код тренеру, чтобы он открыл ваш профиль</Typography>
            <View style={styles.actions}>
              <Button label="Скопировать ссылку" onPress={copy} />
              <Button label="Закрыть" onPress={close} />
            </View>
            <ProfileShareFeedback url={url} feedback={feedback} />
          </Card>
        </ScrollView>
      </SafeAreaView>
    </Modal>
  );
}

const styles = StyleSheet.create({
  fields: { gap: spacing.sm },
  actions: { flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm },
  overlay: { flex: 1, backgroundColor: 'rgba(0,0,0,0.55)' },
  center: { flexGrow: 1, justifyContent: 'center', alignItems: 'center', padding: spacing.md },
  dialog: { width: '100%', maxWidth: 420, gap: spacing.md },
  qr: { alignSelf: 'center' },
});
