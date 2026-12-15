import { useRef, useState } from 'react';
import { View } from 'react-native';
import { templateSetFields, templateSetPayload, type TemplateSetFields, type UnavailableWorkoutFeature } from '../api/workoutPlanning';
import { Button } from '../components/Button';
import { Card } from '../components/Card';
import { FormMessage } from '../components/FormMessage';
import { Input } from '../components/Input';
import { Typography } from '../components/Typography';
import type { Exercise, WorkoutTemplate, WorkoutTemplateDraft } from '../types/workout';
import type { CatalogEntry } from './catalog';
import { dateLabel, workoutStyles } from './ui';
import { localDay, scheduledAt, setSummary } from './data';
import { ExercisePicker } from './ExercisePicker';
import { SetForm } from './ExerciseSets';
import { PlanSetInputs } from './PlanSetInputs';

type DraftSet = { number: number; value?: TemplateSetFields };
type DraftExercise = { key: number; exercise: CatalogEntry; sets: DraftSet[] };

export function TemplateDraft({ feature, day, scheduling = false, assignment = false, initial, busy = false, onSave }: {
  feature?: UnavailableWorkoutFeature; day?: string; scheduling?: boolean; assignment?: boolean;
  initial?: { template: WorkoutTemplate; exercises: Exercise[] };
  busy?: boolean; onSave?: (draft: WorkoutTemplateDraft) => void;
}) {
  const [name, setName] = useState(initial?.template.name ?? '');
  const [date, setDate] = useState(() => day ?? localDay(new Date()));
  const [time, setTime] = useState('');
  const [when, setWhen] = useState<string>();
  const [dateError, setDateError] = useState<string>();
  const [exercises, setExercises] = useState<DraftExercise[]>(() =>
    [...(initial?.template.exercises ?? [])].sort((a, b) => a.position - b.position).map((item, key) => ({
      key,
      exercise: initial?.exercises.find(exercise => exercise.id === item.exercise_id)
        ?? { id: item.exercise_id, name: 'Упражнение недоступно', muscle_group: '', measurement_type: 'reps' },
      sets: [...item.sets].sort((a, b) => a.set_number - b.set_number)
        .map(set => ({ number: set.set_number, value: templateSetFields(set) })),
    })));
  const [catalog, setCatalog] = useState(false);
  const [error, setError] = useState<string>();
  const nextExercise = useRef(exercises.length);

  function add(exercise: CatalogEntry) {
    const key = nextExercise.current++;
    setExercises(previous => [...previous, { key, exercise, sets: [1, 2, 3].map(number => ({ number })) }]);
  }

  function submit() {
    if (!onSave || busy) return;
    setError(undefined);
    try {
      if (!name.trim()) throw new Error('Введи название тренировки.');
      if (!exercises.length) throw new Error('Добавь хотя бы одно упражнение.');
      const items = exercises.map(({ exercise, sets }) => {
        if (!exercise.id) throw new Error(`Выбери «${exercise.name}» из каталога.`);
        return {
          exercise_id: exercise.id,
          sets: sets.flatMap(({ number, value }) => {
            if (!value) return [];
            try {
              return [templateSetPayload(value)];
            } catch (failure) {
              const message = failure instanceof Error ? failure.message : 'Проверь значения.';
              throw new Error(`${exercise.name}, подход №${number}. ${message}`);
            }
          }),
        };
      });
      onSave({ name: name.trim(), exercises: items });
    } catch (failure) {
      setError(failure instanceof Error ? failure.message : 'Не удалось сохранить шаблон.');
    }
  }

  return (
    <View style={workoutStyles.stack}>
      <Card style={workoutStyles.fields}>
        {feature && <Typography variant="caption" tone="muted">{feature.reason} Черновик доступен до закрытия экрана.</Typography>}
        <Input label="Название тренировки" value={name} onChangeText={setName} maxLength={150} editable={!busy} />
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
        <Button label="Добавить упражнение" disabled={busy} onPress={() => setCatalog(true)} />
      </View>
      {catalog && (onSave
        ? <ExercisePicker close={() => setCatalog(false)} add={async (_id, _type, exercise) => add(exercise)} />
        : <ExercisePicker close={() => setCatalog(false)} selectDraft={add} />)}
      {exercises.map(entry => (
        <DraftExerciseCard key={entry.key} entry={entry} busy={busy} persistent={!!onSave} onChange={sets =>
          setExercises(previous => previous.map(item => item.key === entry.key ? { ...item, sets } : item))}
          remove={() => setExercises(previous => previous.filter(item => item.key !== entry.key))} />
      ))}
      <Typography variant="caption" tone="muted">
        Упражнений: {exercises.length} · Заполненных подходов: {
          exercises.reduce((count, item) => count + item.sets.filter(set => set.value).length, 0)
        }
      </Typography>
      <FormMessage message={error} />
      <View style={workoutStyles.row}>
        <Button label={assignment ? 'Подтвердить назначение' : scheduling ? 'Сохранить и запланировать' : 'Сохранить в библиотеку'}
          disabled={!onSave || busy} onPress={submit} variant="primary" />
      </View>
    </View>
  );
}

function DraftExerciseCard({ entry, onChange, remove, busy, persistent }: {
  entry: DraftExercise; onChange: (sets: DraftSet[]) => void; remove: () => void;
  busy: boolean; persistent: boolean;
}) {
  const [editing, setEditing] = useState<number>();
  const { exercise, sets } = entry;
  return (
    <Card style={workoutStyles.fields}>
      <View style={workoutStyles.row}>
        <Typography variant="section">{exercise.name}</Typography>
        <Button label="Удалить упражнение" disabled={busy} onPress={remove} />
      </View>
      {sets.map(set => {
        const value = set.value;
        const type = value ? (value.repetitions ? 'reps' : 'time') : exercise.measurement_type;
        const fields = value ?? templateSetFields();
        const saveFields = (next: TemplateSetFields) =>
          onChange(sets.map(item => item.number === set.number ? { ...item, value: next } : item));
        let summary = `Подход №${set.number} · черновик`;
        if (value) {
          try {
            const payload = templateSetPayload(value);
            summary = Object.values(payload).every(field => field === null)
              ? `Подход №${set.number} · без значений`
              : setSummary({ set_number: set.number, ...payload });
          } catch {
            summary = `Подход №${set.number} · проверь значения`;
          }
        }
        return (
          <View key={set.number} style={workoutStyles.fields}>
            <Typography variant="caption">{summary}</Typography>
            {editing === set.number ? persistent ? (
              <>
                <PlanSetInputs fields={fields} busy={busy} onChange={saveFields} />
                <View style={workoutStyles.row}>
                  <Button label="Закрыть подход" disabled={busy} onPress={() => setEditing(undefined)} />
                </View>
              </>
            ) : (
              <SetForm number={set.number} busy={busy}
                initial={{
                  type,
                  measurement: fields.repetitions || fields.duration_seconds,
                  weight: value?.weight_kg ?? '',
                }}
                close={() => setEditing(undefined)}
                save={async payload => {
                  saveFields(templateSetFields(payload));
                  return true;
                }} />
            ) : (
              <View style={workoutStyles.row}>
                <Button label="Изменить подход" disabled={busy} onPress={() => setEditing(set.number)} />
                <Button label="Удалить подход" disabled={busy} onPress={() => onChange(sets.filter(item => item.number !== set.number))} />
              </View>
            )}
          </View>
        );
      })}
      <View style={workoutStyles.row}>
        <Button label="Добавить подход" disabled={busy} onPress={() => onChange([...sets, { number: (sets.at(-1)?.number ?? 0) + 1 }])} />
      </View>
    </Card>
  );
}
