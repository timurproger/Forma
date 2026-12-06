import { useEffect, useRef, useState } from 'react';
import { View } from 'react-native';
import { Button } from '../components/Button';
import { ChoiceField } from '../components/ChoiceField';
import { FormMessage } from '../components/FormMessage';
import { Input } from '../components/Input';
import { Typography } from '../components/Typography';
import { useTheme } from '../theme/ThemeProvider';
import type { ExerciseDetail, MeasurementType, SetDraft } from '../types/workout';
import { setMeasurementType, setPayload } from './data';
import { errorMessage } from './hooks';
import { newSetDraft, readSetDrafts, starterSetDrafts, writeSetDrafts, type LocalSetDraft, type SetFields } from './setDraftStorage';
import { ConfirmAction, workoutStyles } from './ui';

const setTypes = [
  { value: 'reps', label: 'Повторения + вес' },
  { value: 'time', label: 'Время + вес' },
] as const;

function SetForm({ initial, number, busy, save, change, close }: {
  initial: SetFields; number: number; busy: boolean;
  save: (payload: SetDraft) => Promise<boolean>; change?: (fields: SetFields) => void; close: () => void;
}) {
  const [fields, setFields] = useState(initial);
  const [error, setError] = useState<string>();
  const { type, measurement, weight } = fields;

  function update(next: SetFields) {
    setFields(next);
    setError(undefined);
    change?.(next);
  }

  return (
    <View style={workoutStyles.fields}>
      <ChoiceField label="Тип подхода" options={setTypes} value={type} disabled={busy}
        onChange={value => {
          if (value !== type) update({ ...fields, type: value, measurement: '' });
        }} />
      <Input label={type === 'reps' ? 'Повторения' : 'Длительность (секунды)'}
        value={measurement} onChangeText={value => update({ ...fields, measurement: value })}
        keyboardType="number-pad" editable={!busy} maxLength={10} />
      <Input label={type === 'reps' ? 'Вес (кг)' : 'Вес (кг, необязательно)'}
        value={weight} onChangeText={value => update({ ...fields, weight: value })}
        keyboardType="decimal-pad" editable={!busy} maxLength={8} />
      <FormMessage message={error} />
      <View style={workoutStyles.row}>
        <Button label="Сохранить подход" variant="primary" disabled={busy} onPress={async () => {
          try {
            setError(undefined);
            const payload = setPayload(type, number, measurement, weight, !change && type !== initial.type);
            if (await save(payload) && !change) close();
          } catch (failure) {
            setError(errorMessage(failure));
          }
        }} />
        <Button label={change ? 'Удалить черновик' : 'Закрыть форму'} disabled={busy} onPress={close} />
      </View>
    </View>
  );
}

export function ExerciseSets({ entry, editable, busy, initialDraftType, save, remove }: {
  entry: ExerciseDetail; editable: boolean; busy: boolean; initialDraftType?: MeasurementType;
  save: (payload: SetDraft, setId?: string) => Promise<boolean>; remove: (setId: string) => Promise<boolean>;
}) {
  const { colors } = useTheme();
  const [editing, setEditing] = useState<string>();
  const [drafts, setDrafts] = useState<LocalSetDraft[]>();
  const [storageError, setStorageError] = useState(false);
  const pendingWrite = useRef(Promise.resolve());
  const seed = useRef(initialDraftType);
  const type = entry.exercise.measurement_type;
  const entryId = entry.id;

  useEffect(() => {
    if (!editable) return;
    let active = true;
    const initial = seed.current ? starterSetDrafts(seed.current) : [];
    void readSetDrafts(entryId).then(saved => {
      if (active) {
        setDrafts(saved.length ? saved : initial);
        setStorageError(!saved.length && initial.length > 0);
      }
    }).catch(() => {
      if (active) {
        setDrafts(initial);
        setStorageError(true);
      }
    });
    return () => { active = false; };
  }, [editable, entryId]);

  const savedNumbers = new Set(entry.sets.map(set => set.set_number));
  const visibleDrafts = editable ? (drafts ?? []).filter(draft => !savedNumbers.has(draft.number)) : [];
  const rows = [...entry.sets, ...visibleDrafts].sort((a, b) =>
    ('id' in a ? a.set_number : a.number) - ('id' in b ? b.set_number : b.number));

  function updateDrafts(next: LocalSetDraft[]) {
    setDrafts(next);
    pendingWrite.current = pendingWrite.current.then(async () => {
      try {
        await writeSetDrafts(entryId, next);
        setStorageError(false);
      } catch {
        setStorageError(true);
      }
    });
  }

  return (
    <View style={workoutStyles.fields}>
      {rows.length === 0 && (!editable || drafts) &&
        <Typography variant="caption" tone="muted">Подходов пока нет.</Typography>}
      {editable && storageError && <FormMessage message="Не удалось сохранить черновики на устройстве." />}
      {rows.map(row => {
        if (!('id' in row)) {
          const rest = visibleDrafts.filter(draft => draft.number !== row.number);
          return (
            <View key={`draft-${row.number}`} style={[workoutStyles.entry, { borderColor: colors.line }]}>
              <Typography variant="caption">Подход №{row.number} · черновик</Typography>
              <SetForm initial={row} number={row.number} busy={busy}
                change={fields => updateDrafts([...rest, { ...fields, number: row.number }])}
                close={() => updateDrafts(rest)} save={async payload => {
                  const saved = await save(payload);
                  if (saved) updateDrafts(rest);
                  return saved;
                }} />
            </View>
          );
        }
        const setType = setMeasurementType(row, type);
        return (
          <View key={row.id} style={[workoutStyles.entry, { borderColor: colors.line }]}>
            <Typography variant="caption">
              {row.set_number}. {[
                row.repetitions != null && `${row.repetitions} повт.`,
                row.duration_seconds != null && `${row.duration_seconds} сек.`,
                row.weight_kg != null && `${row.weight_kg} кг`,
              ].filter(Boolean).join(' · ')}
            </Typography>
            {editable && editing === row.id ? (
              <SetForm number={row.set_number} busy={busy} initial={{
                type: setType,
                measurement: (setType === 'reps' ? row.repetitions : row.duration_seconds)?.toString() ?? '',
                weight: row.weight_kg ?? '',
              }} save={payload => save(payload, row.id)} close={() => setEditing(undefined)} />
            ) : editable && (
              <View style={workoutStyles.row}>
                <Button label="Изменить подход" disabled={busy} onPress={() => setEditing(row.id)} />
                <ConfirmAction label="Удалить подход" question={`Удалить подход №${row.set_number}?`}
                  disabled={busy} onConfirm={async () => {
                    const removed = await remove(row.id);
                    if (removed && drafts?.some(draft => draft.number === row.set_number)) updateDrafts(visibleDrafts);
                    return removed;
                  }} />
              </View>
            )}
          </View>
        );
      })}
      {editable && <Button label="Добавить подход" disabled={busy || !drafts} onPress={() => {
        const lastNumber = rows.reduce((last, row) => Math.max(last, 'id' in row ? row.set_number : row.number), 0);
        updateDrafts([...visibleDrafts, newSetDraft(lastNumber + 1, type)]);
      }} />}
    </View>
  );
}
