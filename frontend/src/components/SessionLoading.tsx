import { ActivityIndicator, StyleSheet, View } from 'react-native';
import { useAuth } from '../auth/AuthProvider';
import { useTheme } from '../theme/ThemeProvider';
import { Button } from './Button';
import { Card } from './Card';
import { FormMessage } from './FormMessage';
import { Typography } from './Typography';

export function SessionLoading() {
  const auth = useAuth();
  const { colors } = useTheme();
  if (auth.status !== 'loading') return null;
  return (
    <View style={[styles.shell, { backgroundColor: colors.background }]}>
      <Card style={styles.card}>
        {auth.error ? (
          <>
            <Typography variant="section">Не удалось восстановить сессию</Typography>
            <FormMessage message={auth.error} />
            <Button label="Повторить" variant="primary" onPress={() => { void auth.retryRestore(); }} />
            <Button label="Войти снова" variant="quiet" onPress={() => { void auth.signOut(); }} />
          </>
        ) : (
          <>
            <ActivityIndicator color={colors.highlight} />
            <Typography variant="caption" tone="muted" style={styles.note}>Проверяем сессию…</Typography>
          </>
        )}
      </Card>
    </View>
  );
}

const styles = StyleSheet.create({
  shell: { flex: 1, alignItems: 'center', justifyContent: 'center', padding: 18 },
  card: { width: '100%', maxWidth: 360, gap: 14 },
  note: { textAlign: 'center' },
});
