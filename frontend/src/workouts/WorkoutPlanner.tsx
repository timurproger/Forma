import type { Href } from 'expo-router';
import { useState } from 'react';
import { View } from 'react-native';
import { Button } from '../components/Button';
import { Card } from '../components/Card';
import { ChoiceField } from '../components/ChoiceField';
import { EmptyState } from '../components/EmptyState';
import { FormMessage } from '../components/FormMessage';
import { Input } from '../components/Input';
import type { Workout } from '../types/workout';
import { localDay, scheduledAt } from './data';
import { useMutation, useResource, useWorkoutApi } from './hooks';
import { ResourceStatus, WorkoutForm, workoutStyles } from './ui';

const modes = [
  { value: 'template', label: 'Выбрать готовую тренировку' },
  { value: 'single', label: 'Создать разовую тренировку' },
] as const;
type Mode = typeof modes[number]['value'];

export function WorkoutPlanner({ initialDay, studentId, blocked = false, onCreated, back }: {
  initialDay?: string; studentId?: string; blocked?: boolean; onCreated: (workout: Workout) => void;
  back: { href: Href; label: string };
}) {
  const api = useWorkoutApi();
  const templates = useResource(api.listTemplates);
  const mutation = useMutation();
  const [mode, setMode] = useState<Mode>('template');
  const [selectedId, setSelectedId] = useState<string>();
  const [day, setDay] = useState(() => initialDay ?? localDay(new Date()));
  const [time, setTime] = useState('18:00');
  const [dateError, setDateError] = useState<string>();
  const selected = templates.data?.find(template => template.id === selectedId);

  const target = studentId ? { user_id: studentId } : {};

  function scheduleTemplate() {
    if (!selected || blocked || mutation.busy || templates.loading || templates.error) return;
    let scheduled_at: string;
    try {
      scheduled_at = scheduledAt(day, time);
      setDateError(undefined);
    } catch (error) {
      setDateError(error instanceof Error ? error.message : 'Проверь дату и время.');
      return;
    }
    void mutation.run(async () => onCreated(await api.createFromTemplate({ ...target, template_id: selected.id, scheduled_at })));
  }

  return (
    <View style={workoutStyles.stack}>
      <ChoiceField<Mode> label="Способ планирования" options={modes} value={mode}
        disabled={mutation.busy} onChange={setMode} />
      {mode === 'template' ? (
        <Card style={workoutStyles.fields}>
          <ResourceStatus loading={templates.loading} error={templates.error} reload={templates.reload} />
          {!templates.loading && !templates.error && templates.data?.length === 0 && (
            <EmptyState title="Библиотека пуста" message="Создай шаблон в разделе «Мои тренировки»." />
          )}
          {templates.data && templates.data.length > 0 && (
            <ChoiceField label="Шаблон" options={templates.data.map(template =>
              ({ value: template.id, label: template.name }))}
              value={selectedId ?? ''} disabled={mutation.busy} onChange={setSelectedId} />
          )}
          {selected && (
            <>
              <Input label="Дата (ГГГГ-ММ-ДД)" value={day} editable={!mutation.busy} maxLength={10}
                onChangeText={value => { setDay(value); setDateError(undefined); }} />
              <Input label="Время (ЧЧ:ММ)" value={time} editable={!mutation.busy} maxLength={5}
                onChangeText={value => { setTime(value); setDateError(undefined); }} />
              <FormMessage message={dateError} />
              <Button label="Запланировать" variant="primary" onPress={scheduleTemplate}
                disabled={blocked || mutation.busy || templates.loading || !!templates.error} />
            </>
          )}
        </Card>
      ) : (
        <WorkoutForm day={day} busy={blocked || mutation.busy} onSave={draft => {
          if (!blocked) void mutation.run(async () => onCreated(await api.create({ ...draft, ...target })));
        }} />
      )}
      <FormMessage message={mutation.error} />
      <View style={workoutStyles.row}>
        <Button href={back.href} label={back.label} disabled={mutation.busy} />
      </View>
    </View>
  );
}
