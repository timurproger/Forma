import { useState } from 'react';
import { Clipboard, Platform, Share, StyleSheet, View } from 'react-native';
import { Button } from '../components/Button';
import { FormMessage } from '../components/FormMessage';
import { Typography } from '../components/Typography';
import { spacing } from '../theme/tokens';
import { profileUrl } from './profileLinks';

type ShareFeedback = { message: string; error: boolean };

export function useProfileShare(username: string) {
  const url = profileUrl(username);
  const [feedback, setFeedback] = useState<ShareFeedback>();

  async function copy() {
    try {
      if (Platform.OS === 'web') await navigator.clipboard.writeText(url);
      else Clipboard.setString(url);
      setFeedback({ message: 'Ссылка скопирована.', error: false });
    } catch {
      setFeedback({ message: 'Скопируй ссылку вручную.', error: true });
    }
  }

  async function share() {
    try {
      if (Platform.OS !== 'web') await Share.share({ message: url });
      else if (typeof navigator.share === 'function') await navigator.share({ title: username, url });
      else await copy();
    } catch (error) {
      if (!(error instanceof Error && error.name === 'AbortError')) await copy();
    }
  }

  return { url, feedback, copy, share };
}

export function ProfileShareFeedback({ url, feedback }: { url: string; feedback?: ShareFeedback }) {
  if (!feedback) return null;
  return (
    <>
      <FormMessage message={feedback.message} error={feedback.error} />
      {feedback.error && <Typography selectable variant="caption">{url}</Typography>}
    </>
  );
}

export function ShareProfile({ username }: { username: string }) {
  const { url, feedback, copy, share } = useProfileShare(username);
  return (
    <View style={styles.fields}>
      <View style={styles.actions}>
        <Button label="Поделиться профилем" onPress={share} />
        <Button label="Скопировать ссылку" variant="quiet" onPress={copy} />
      </View>
      <ProfileShareFeedback url={url} feedback={feedback} />
    </View>
  );
}

const styles = StyleSheet.create({
  fields: { gap: spacing.md },
  actions: { flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm },
});
