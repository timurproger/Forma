import { Redirect, useLocalSearchParams, useRouter } from 'expo-router';
import { useState } from 'react';
import { KeyboardAvoidingView, Platform, StyleSheet, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { ApiError } from '../api/client';
import { useAuth } from '../auth/AuthProvider';
import { levels, roles, validateRegistration } from '../auth/validation';
import { isProfileUsername, profileHref } from '../coach/profileLinks';
import { useTheme } from '../theme/ThemeProvider';
import type { TrainingLevel, UserRole } from '../types/auth';
import { Brand } from './Brand';
import { Button } from './Button';
import { Card } from './Card';
import { ChoiceField } from './ChoiceField';
import { FormMessage } from './FormMessage';
import { Glow } from './Glow';
import { ThemeToggle } from './Header';
import { Input } from './Input';
import { Screen } from './Screen';
import { SessionLoading } from './SessionLoading';
import { Typography } from './Typography';

export function AuthScreen({ registeredAccount: isLogin }: { registeredAccount: boolean }) {
  const { colors } = useTheme();
  const auth = useAuth();
  const router = useRouter();
  const { registered, profile } = useLocalSearchParams<{ registered?: string; profile?: string }>();
  const returnProfile = isProfileUsername(profile) ? profile : undefined;
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [confirmation, setConfirmation] = useState('');
  const [username, setUsername] = useState('');
  const [role, setRole] = useState<UserRole>('student');
  const [level, setLevel] = useState<TrainingLevel>('beginner');
  const [visible, setVisible] = useState(false);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState('');
  const [fields, setFields] = useState<Record<string, string>>({});

  if (auth.status === 'loading') return <SessionLoading />;
  if (auth.status === 'authenticated') return <Redirect href={returnProfile ? profileHref(returnProfile) : '/'} />;

  async function submit() {
    if (busy) return;
    const credentials = { email: email.trim(), password };
    const registration = { ...credentials, username: username.trim(), role, level };
    const invalid = isLogin
      ? {
        ...(!credentials.email && { email: 'Укажи адрес электронной почты.' }),
        ...(!password && { password: 'Введи пароль.' }),
      }
      : validateRegistration(registration, confirmation);
    setFields(invalid);
    setMessage('');
    if (Object.keys(invalid).length) return;
    setBusy(true);
    try {
      if (isLogin) {
        await auth.signIn(credentials);
      } else {
        await auth.register(registration);
        router.replace({ pathname: '/login', params: { registered: '1', profile: returnProfile } });
      }
      setPassword('');
      setConfirmation('');
    } catch (error) {
      if (error instanceof ApiError) {
        setFields(error.fields);
        setMessage(
          isLogin && error.status === 401 ? 'Неверная электронная почта или пароль.'
            : !isLogin && error.status === 409 ? 'Этот адрес уже зарегистрирован.'
            : error.message,
        );
      } else {
        setMessage('Не удалось сохранить сессию. Попробуй снова.');
      }
    } finally {
      setBusy(false);
    }
  }

  return (
    <SafeAreaView style={[styles.container, { backgroundColor: colors.background }]}>
      <Glow id={isLogin ? 'login-glow' : 'register-glow'} color={colors.loginGlow} opacity={0.75} top="0%" />
      <KeyboardAvoidingView style={styles.container} behavior={Platform.OS === 'ios' ? 'padding' : undefined}>
        <Screen contentStyle={styles.center}>
          <Card style={styles.card}>
            <View style={styles.header}>
              <Brand />
              <ThemeToggle compact />
            </View>
            <View style={styles.intro}>
              <Typography variant="title" accessibilityRole="header" style={styles.title}>
                {isLogin ? 'Твоя сила — твой план.' : 'Регистрация'}
              </Typography>
              <Typography tone="muted">
                {isLogin ? 'Все программы, тренировки и результаты в одном месте.' : 'Создай аккаунт Forma.'}
              </Typography>
            </View>
            <FormMessage message={auth.notice} />
            {isLogin && registered === '1' && (
              <FormMessage message="Аккаунт создан. Войди с новым паролем." error={false} />
            )}
            {!isLogin && (
              <View style={styles.field}>
                <Input label="Имя пользователя" placeholder="Твоё имя" autoComplete="username"
                  value={username} onChangeText={setUsername} editable={!busy} />
                <FormMessage message={fields.username} />
              </View>
            )}
            <View style={styles.field}>
              <Input label="Электронная почта" placeholder="name@example.com" autoCapitalize="none"
                inputMode="email" autoComplete="email" autoCorrect={false}
                value={email} onChangeText={setEmail} editable={!busy} />
              <FormMessage message={fields.email} />
            </View>
            <View style={styles.field}>
              <Input label="Пароль" placeholder="Введи свой пароль" secureTextEntry={!visible}
                autoCapitalize="none" autoCorrect={false}
                autoComplete={isLogin ? 'current-password' : 'new-password'}
                value={password} onChangeText={setPassword} editable={!busy}
                onSubmitEditing={isLogin ? () => { void submit(); } : undefined} />
              <FormMessage message={fields.password} />
              <Button label={visible ? 'Скрыть пароль' : 'Показать пароль'} variant="quiet"
                onPress={() => setVisible(!visible)} style={styles.visibility} />
            </View>
            {!isLogin && (
              <>
                <View style={styles.field}>
                  <Input label="Подтверждение пароля" secureTextEntry={!visible} autoCapitalize="none"
                    autoCorrect={false} autoComplete="new-password" value={confirmation}
                    onChangeText={setConfirmation} editable={!busy} />
                  <FormMessage message={fields.confirmation} />
                </View>
                <ChoiceField<UserRole> label="Роль" options={roles} value={role} onChange={setRole} disabled={busy} />
                <FormMessage message={fields.role} />
                <ChoiceField<TrainingLevel> label="Уровень подготовки" options={levels} value={level}
                  onChange={setLevel} disabled={busy} />
                <FormMessage message={fields.level} />
              </>
            )}
            <FormMessage message={message} />
            <Button label={busy ? (isLogin ? 'Входим…' : 'Создаём аккаунт…') : (isLogin ? 'Войти' : 'Создать аккаунт')}
              icon="arrow" variant="primary" disabled={busy} onPress={() => { void submit(); }} />
            <Button href={{ pathname: isLogin ? '/register' : '/login', params: { profile: returnProfile } }}
              label={isLogin ? 'Регистрация' : 'Войти в свой аккаунт'} variant="quiet" disabled={busy} />
          </Card>
        </Screen>
      </KeyboardAvoidingView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1 },
  center: { justifyContent: 'center', alignItems: 'center' },
  card: { width: '100%', maxWidth: 420, borderRadius: 24, padding: 25, gap: 14 },
  header: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', gap: 8 },
  intro: { gap: 7, marginTop: 6, marginBottom: 2 },
  title: { fontSize: 28, lineHeight: 33 },
  field: { gap: 4 },
  visibility: { alignSelf: 'flex-start', marginLeft: -9 },
});
