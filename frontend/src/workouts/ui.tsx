import { useState } from 'react';
import { ActivityIndicator, StyleSheet, View } from 'react-native';
import { Button } from '../components/Button';
import { Card } from '../components/Card';
import { FormMessage } from '../components/FormMessage';
import { Input } from '../components/Input';
import { Typography } from '../components/Typography';
import { useTheme } from '../theme/ThemeProvider';
import { radius, spacing } from '../theme/tokens';
import type { Workout, WorkoutDraft } from '../types/workout';
import { localDay, localTime, scheduledAt, statusLabels } from './data';
import { errorMessage } from './hooks';

export const workoutLink = (id: string) => ({ pathname: '/workout' as const, params: { id } });
export const newWorkoutLink = (date?: string) => ({ pathname: '/workouts/new' as const, params: { date } });
export const planWorkoutLink = (date: string) => ({ pathname: '/workouts/plan' as const, params: { date } });
export const templateDraftLink = (date?: string) => ({ pathname: '/workouts/template' as const, params: { date } });
export const historyLink = { pathname: '/workouts' as const, params: { view: 'history' } };
export const dateLabel = (iso: string) => new Date(iso).toLocaleString('ru-RU', {
  year: 'numeric', month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit',
});

export const workoutStyles = StyleSheet.create({
  stack: { gap: spacing.section },
  fields: { gap: 12 },
  row: { flexDirection: 'row', alignItems: 'center', flexWrap: 'wrap', gap: 8 },
  content: { flexGrow: 1, flexShrink: 1, minWidth: 140, gap: 4 },
  entry: { borderWidth: 1, borderRadius: radius.button, padding: spacing.md, gap: 8 },
});

export function ResourceStatus({ loading, error, reload }: {
  loading: boolean; error?: string; reload: () => void;
}) {
  const { colors } = useTheme();
  if (!loading && !error) return null;
  return (
    <View style={workoutStyles.row}>
      {loading && <ActivityIndicator color={colors.highlight} accessibilityLabel="Загрузка" />}
      <FormMessage message={error} />
      {error && <Button label="Повторить" onPress={reload} />}
    </View>
  );
}

export function WorkoutRow({ workout, date = workout.scheduled_at, exerciseCount }: {
  workout: Workout; date?: string; exerciseCount?: number;
}) {
  const { colors } = useTheme();
  return (
    <View style={[workoutStyles.entry, workoutStyles.row, { borderColor: colors.line }]}>
      <View style={workoutStyles.content}>
        <Typography variant="section">{workout.name}</Typography>
        <Typography variant="caption" tone="muted">{dateLabel(date)} · {statusLabels[workout.status]}</Typography>
        {exerciseCount !== undefined && <Typography variant="caption" tone="muted">Упражнений: {exerciseCount}</Typography>}
      </View>
      <Button href={workoutLink(workout.id)} label="Открыть" accessibilityLabel={`Открыть: ${workout.name}`} icon="arrow" />
    </View>
  );
}

export function ConfirmAction({ label, question, onConfirm, disabled }: {
  label: string; question: string; onConfirm: () => Promise<boolean>; disabled: boolean;
}) {
  const [confirm, setConfirm] = useState(false);
  if (!confirm) return <Button label={label} disabled={disabled} onPress={() => setConfirm(true)} />;
  return (
    <View style={workoutStyles.fields}>
      <Typography variant="caption">{question}</Typography>
      <View style={workoutStyles.row}>
        <Button label="Подтвердить" disabled={disabled} onPress={async () => {
          if (await onConfirm()) setConfirm(false);
        }} />
        <Button label="Назад" variant="quiet" disabled={disabled} onPress={() => setConfirm(false)} />
      </View>
    </View>
  );
}

export function WorkoutForm({ initial, day, busy, onSave }: {
  initial?: WorkoutDraft; day?: string; busy: boolean; onSave: (draft: WorkoutDraft) => void;
}) {
  const [date] = useState(() => initial ? new Date(initial.scheduled_at) : new Date());
  const [name, setName] = useState(initial?.name ?? '');
  const [dateText, setDateText] = useState(day || localDay(date));
  const [time, setTime] = useState(initial ? localTime(date) : '18:00');
  const [error, setError] = useState<string>();

  return (
    <Card style={workoutStyles.fields}>
      <Input label="Название тренировки" value={name} onChangeText={setName} maxLength={150} editable={!busy} />
      <Input label="Дата (ГГГГ-ММ-ДД)" value={dateText} onChangeText={setDateText} maxLength={10} editable={!busy} />
      <Input label="Время (ЧЧ:ММ)" value={time} onChangeText={setTime} maxLength={5} editable={!busy} />
      <FormMessage message={error} />
      <Button label="Сохранить тренировку" variant="primary" disabled={busy} onPress={() => {
        setError(undefined);
        try {
          if (!name.trim()) throw new Error('Введи название тренировки.');
          const unchanged = initial && dateText === localDay(date) && time === localTime(date);
          onSave({ name: name.trim(), scheduled_at: unchanged ? initial.scheduled_at : scheduledAt(dateText, time) });
        } catch (failure) {
          setError(errorMessage(failure));
        }
      }} />
    </Card>
  );
}
