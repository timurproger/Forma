import { useRef, useState } from 'react';
import { View } from 'react-native';
import type { UnavailableWorkoutFeature } from '../api/workoutPlanning';
import { Button } from '../components/Button';
import { Card } from '../components/Card';
import { FormMessage } from '../components/FormMessage';
import { Input } from '../components/Input';
import { Typography } from '../components/Typography';
import type { SetDraft } from '../types/workout';
import type { CatalogEntry } from './catalog';
import { dateLabel, workoutStyles } from './ui';
import { localDay, scheduledAt, setSummary } from './data';
import { ExercisePicker } from './ExercisePicker';
import { SetForm } from './ExerciseSets';

type DraftSet = { number: number; value?: SetDraft };
type DraftExercise = { key: number; exercise: CatalogEntry; sets: DraftSet[] };

export function TemplateDraft({ feature, day, scheduling = false, assignment = false }: {
  feature: UnavailableWorkoutFeature; day?: string; scheduling?: boolean; assignment?: boolean;
}) {
  const [name, setName] = useState('');
  const [date, setDate] = useState(() => day ?? localDay(new Date()));
  const [time, setTime] = useState('');
  const [when, setWhen] = useState<string>();
  const [dateError, setDateError] = useState<string>();
  const [exercises, setExercises] = useState<DraftExercise[]>([]);
  const [catalog, setCatalog] = useState(false);
  const nextExercise = useRef(0);

  function add(exercise: CatalogEntry) {
    const key = nextExercise.current++;
    setExercises(previous => [...previous, { key, exercise, sets: [1, 2, 3].map(number => ({ number })) }]);
  }

  return (
    <View style={workoutStyles.stack}>
      <Card style={workoutStyles.fields}>
        <Typography variant="caption" tone="muted">{feature.reason} Черновик доступен до закрытия экрана.</Typography>
        <Input label="Название тренировки" value={name} onChangeText={setName} maxLength={150} />
        {scheduling && (
          <>
            <Input label="Дата (ГГГГ-ММ-ДД)" value={date} onChangeText={value => {
              setDate(value); setWhen(undefined); setDateError(undefined);
            }} maxLength={10} />
            <Input label="Время (ЧЧ:ММ)" value={time} onChangeText={value => {
              setTime(value); setWhen(undefined); setDateError(undefined);
            }} maxLength={5} placeholder="18:00" />
            <View style={workoutStyles.row}>
              <Button label="Проверить дату и время" onPress={() => {
                try {
                  setWhen(scheduledAt(date, time || '18:00'));
                  setDateError(undefined);
                } catch (error) {
                  setDateError(error instanceof Error ? error.message : 'Проверь дату и время.');
                }
              }} />
              {when && <Typography variant="caption">{dateLabel(when)}</Typography>}
              <FormMessage message={dateError} />
            </View>
          </>
        )}
      </Card>
      <View style={workoutStyles.row}>
        <Typography variant="section" accessibilityRole="header">Плановые упражнения</Typography>
        <Button label="Добавить упражнение" onPress={() => setCatalog(true)} />
      </View>
      {catalog && <ExercisePicker close={() => setCatalog(false)} selectDraft={add} />}
      {exercises.map(entry => (
        <DraftExerciseCard key={entry.key} entry={entry} onChange={sets =>
          setExercises(previous => previous.map(item => item.key === entry.key ? { ...item, sets } : item))}
          remove={() => setExercises(previous => previous.filter(item => item.key !== entry.key))} />
      ))}
      <Typography variant="caption" tone="muted">
        Упражнений: {exercises.length} · Заполненных подходов: {
          exercises.reduce((count, item) => count + item.sets.filter(set => set.value).length, 0)
        }
      </Typography>
      <View style={workoutStyles.row}>
        <Button label={assignment ? 'Подтвердить назначение' : scheduling ? 'Сохранить и запланировать' : 'Сохранить в библиотеку'}
          disabled variant="primary" />
      </View>
    </View>
  );
}

function DraftExerciseCard({ entry, onChange, remove }: {
  entry: DraftExercise; onChange: (sets: DraftSet[]) => void; remove: () => void;
}) {
  const [editing, setEditing] = useState<number>();
  const { exercise, sets } = entry;
  return (
    <Card style={workoutStyles.fields}>
      <View style={workoutStyles.row}>
        <Typography variant="section">{exercise.name}</Typography>
        <Button label="Удалить упражнение" onPress={remove} />
      </View>
      {sets.map(set => {
        const value = set.value;
        const type = value ? (value.repetitions != null ? 'reps' : 'time') : exercise.measurement_type;
        return (
          <View key={set.number} style={workoutStyles.fields}>
            <Typography variant="caption">{value ? setSummary(value) : `Подход №${set.number} · черновик`}</Typography>
            {editing === set.number ? (
              <SetForm number={set.number} busy={false}
                initial={{
                  type,
                  measurement: (value?.repetitions ?? value?.duration_seconds)?.toString() ?? '',
                  weight: value?.weight_kg ?? '',
                }}
                close={() => setEditing(undefined)}
                save={async payload => {
                  onChange(sets.map(item => item.number === set.number ? { ...item, value: payload } : item));
                  return true;
                }} />
            ) : (
              <View style={workoutStyles.row}>
                <Button label="Изменить подход" onPress={() => setEditing(set.number)} />
                <Button label="Удалить подход" onPress={() => onChange(sets.filter(item => item.number !== set.number))} />
              </View>
            )}
          </View>
        );
      })}
      <View style={workoutStyles.row}>
        <Button label="Добавить подход" onPress={() => onChange([...sets, { number: (sets.at(-1)?.number ?? 0) + 1 }])} />
      </View>
    </Card>
  );
}
