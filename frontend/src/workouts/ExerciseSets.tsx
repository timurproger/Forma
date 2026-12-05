import { useState } from 'react';
import { View } from 'react-native';
import { Button } from '../components/Button';
import { FormMessage } from '../components/FormMessage';
import { Input } from '../components/Input';
import { Typography } from '../components/Typography';
import { useTheme } from '../theme/ThemeProvider';
import type { ExerciseDetail, ExerciseSet, MeasurementType, SetDraft } from '../types/workout';
import { setPayload } from './data';
import { errorMessage } from './hooks';
import { ConfirmAction, workoutStyles } from './ui';

function SetForm({ type, number, item, busy, save, close }: {
  type: MeasurementType; number: number; item?: ExerciseSet; busy: boolean;
  save: (payload: SetDraft) => Promise<boolean>; close: () => void;
}) {
  const value = type === 'reps' ? item?.repetitions : item?.duration_seconds;
  const [measurement, setMeasurement] = useState(value?.toString() ?? '');
  const [weight, setWeight] = useState(item?.weight_kg ?? '');
  const [error, setError] = useState<string>();
  return (
    <View style={workoutStyles.fields}>
      <Typography variant="caption">Подход №{number}</Typography>
      <Input label={type === 'reps' ? 'Повторения' : 'Длительность (секунды)'}
        value={measurement} onChangeText={setMeasurement} keyboardType="number-pad" editable={!busy} maxLength={10} />
      <Input label="Вес (кг, необязательно)" value={weight} onChangeText={setWeight}
        keyboardType="decimal-pad" editable={!busy} maxLength={8} />
      <FormMessage message={error} />
      <View style={workoutStyles.row}>
        <Button label="Сохранить подход" variant="primary" disabled={busy} onPress={async () => {
          try {
            setError(undefined);
            if (await save(setPayload(type, number, measurement, weight))) close();
          } catch (failure) {
            setError(errorMessage(failure));
          }
        }} />
        <Button label="Закрыть форму" disabled={busy} onPress={close} />
      </View>
    </View>
  );
}

export function ExerciseSets({ entry, editable, busy, startAdding, save, remove }: {
  entry: ExerciseDetail; editable: boolean; busy: boolean; startAdding?: boolean;
  save: (payload: SetDraft, setId?: string) => Promise<boolean>; remove: (setId: string) => Promise<boolean>;
}) {
  const { colors } = useTheme();
  const [editing, setEditing] = useState<string | undefined>(startAdding ? 'new' : undefined);
  const type = entry.exercise.measurement_type;
  const latest = entry.sets.at(-1)?.set_number ?? 0;
  return (
    <View style={workoutStyles.fields}>
      {entry.sets.length === 0 && <Typography variant="caption" tone="muted">Подходов пока нет.</Typography>}
      {entry.sets.map(set => (
        <View key={set.id} style={[workoutStyles.entry, { borderColor: colors.line }]}>
          <Typography variant="caption">
            {set.set_number}. {type === 'reps' ? `${set.repetitions ?? '—'} повт.` : `${set.duration_seconds ?? '—'} сек.`}
            {set.weight_kg !== null && ` · ${set.weight_kg} кг`}
          </Typography>
          {editable && editing === set.id ? (
            <SetForm type={type} item={set} number={set.set_number} busy={busy}
              save={payload => save(payload, set.id)} close={() => setEditing(undefined)} />
          ) : editable && (
            <View style={workoutStyles.row}>
              <Button label="Изменить подход" disabled={busy} onPress={() => setEditing(set.id)} />
              <ConfirmAction label="Удалить подход" question={`Удалить подход №${set.set_number}?`}
                disabled={busy} onConfirm={() => remove(set.id)} />
            </View>
          )}
        </View>
      ))}
      {editable && (editing === 'new' ? (
        <SetForm type={type} number={latest + 1} busy={busy} save={save} close={() => setEditing(undefined)} />
      ) : <Button label="Добавить подход" disabled={busy} onPress={() => setEditing('new')} />)}
    </View>
  );
}
