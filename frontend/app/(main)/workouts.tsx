import { StyleSheet } from 'react-native';
import { Button } from '../../src/components/Button';
import { Card } from '../../src/components/Card';
import { EmptyState } from '../../src/components/EmptyState';
import { Header } from '../../src/components/Header';
import { Screen } from '../../src/components/Screen';
import { Typography } from '../../src/components/Typography';

export default function WorkoutsScreen() {
  return (
    <Screen>
      <Header title="Тренировки" />
      <Card style={styles.card}>
        <Typography variant="section" accessibilityRole="header">Мои тренировки</Typography>
        <EmptyState
          title="Тренировок пока нет"
          message="Здесь появятся запланированные и выполненные занятия."
        />
        <Button href="/calendar" label="Открыть календарь" icon="calendar" style={styles.action} />
      </Card>
    </Screen>
  );
}

const styles = StyleSheet.create({
  card: { gap: 16 },
  action: { alignSelf: 'flex-start' },
});
