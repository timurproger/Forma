import { useState } from 'react';
import { StyleSheet, View } from 'react-native';
import { ApiError } from '../../src/api/client';
import { useAuth } from '../../src/auth/AuthProvider';
import { levels, roles, validateUsername } from '../../src/auth/validation';
import { Button } from '../../src/components/Button';
import { Card } from '../../src/components/Card';
import { ChoiceField } from '../../src/components/ChoiceField';
import { FormMessage } from '../../src/components/FormMessage';
import { Header } from '../../src/components/Header';
import { Input } from '../../src/components/Input';
import { Screen } from '../../src/components/Screen';
import { Typography } from '../../src/components/Typography';
import type { ProfileUpdate, UserProfile } from '../../src/types/auth';

function ProfileForm({ user, save, signOut }: {
  user: UserProfile;
  save(changes: ProfileUpdate): Promise<void>;
  signOut(): Promise<void>;
}) {
  const [username, setUsername] = useState(user.username);
  const [level, setLevel] = useState(user.level);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState<{ text: string; error: boolean }>();
  const dirty = username.trim() !== user.username || level !== user.level;

  async function submit() {
    if (!dirty || busy) return;
    const reason = validateUsername(username);
    if (reason) {
      setMessage({ text: reason, error: true });
      return;
    }

    setBusy(true);
    setMessage(undefined);
    try {
      await save({
        ...(username.trim() !== user.username && { username: username.trim() }),
        ...(level !== user.level && { level }),
      });
      setMessage({ text: 'Профиль обновлён.', error: false });
    } catch (error) {
      setMessage({
        text: error instanceof ApiError
          ? error.fields.username ?? error.fields.level ?? error.message
          : 'Не удалось сохранить профиль.',
        error: true,
      });
    } finally {
      setBusy(false);
    }
  }

  return (
    <Screen>
      <Header title="Профиль" />
      <Card style={styles.card}>
        <Typography variant="section" accessibilityRole="header">Аккаунт Forma</Typography>
        <View style={styles.details}>
          <Typography variant="caption" tone="muted">Электронная почта</Typography>
          <Typography selectable>{user.email}</Typography>
          <Typography variant="caption" tone="muted">Роль</Typography>
          <Typography>{roles.find((role) => role.value === user.role)?.label}</Typography>
        </View>
        <Input label="Имя пользователя" value={username} onChangeText={setUsername} editable={!busy} />
        <ChoiceField<UserProfile['level']> label="Уровень подготовки" options={levels} value={level} onChange={setLevel} disabled={busy} />
        <FormMessage message={message?.text} error={message?.error} />
        <View style={styles.actions}>
          <Button label={busy ? 'Сохраняем…' : 'Сохранить'} variant="primary"
            disabled={busy || !dirty} onPress={() => { void submit(); }} />
          <Button href="/coach" label={user.role === 'trainer' ? 'Мои ученики' : 'Тренер'} />
          <Button label="Выйти из аккаунта" onPress={() => { void signOut(); }} />
        </View>
      </Card>
    </Screen>
  );
}

export default function ProfileScreen() {
  const auth = useAuth();
  if (auth.status !== 'authenticated') return null;
  return <ProfileForm key={auth.user.id} user={auth.user} save={auth.updateProfile} signOut={auth.signOut} />;
}

const styles = StyleSheet.create({
  card: { gap: 16, maxWidth: 630 },
  details: { gap: 5 },
  actions: { flexDirection: 'row', flexWrap: 'wrap', gap: 9 },
});
