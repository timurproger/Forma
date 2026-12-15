import { useLocalSearchParams, useRouter } from 'expo-router';
import { useCallback } from 'react';
import { View } from 'react-native';
import { workoutLibrary } from '../../../src/api/workoutPlanning';
import { Button } from '../../../src/components/Button';
import { FormMessage } from '../../../src/components/FormMessage';
import { Header } from '../../../src/components/Header';
import { Screen } from '../../../src/components/Screen';
import { TemplateDraft } from '../../../src/workouts/TemplateDraft';
import { useMutation, useResource, useWorkoutApi } from '../../../src/workouts/hooks';
import { planWorkoutLink, ResourceStatus, workoutStyles } from '../../../src/workouts/ui';

export default function WorkoutTemplateScreen() {
  const { date, id } = useLocalSearchParams<{ date?: string; id?: string }>();
  return (
    <Screen>
      <Header title={id ? 'Шаблон тренировки' : 'Новый шаблон тренировки'} />
      <View style={workoutStyles.stack}>
        {date ? <TemplateDraft key={date} feature={workoutLibrary} day={date} scheduling />
          : <LibraryEditor key={id ?? 'new'} id={id} />}
        <View style={workoutStyles.row}>
          <Button href={date ? planWorkoutLink(date) : '/workouts'} label={date ? 'К планированию' : 'К библиотеке'} />
        </View>
      </View>
    </Screen>
  );
}

function LibraryEditor({ id }: { id?: string }) {
  const api = useWorkoutApi();
  const router = useRouter();
  const mutation = useMutation();
  const load = useCallback(async () => {
    if (!id) return null;
    const template = await api.getTemplate(id);
    const ids = [...new Set(template.exercises.map(item => item.exercise_id))];
    const exercises = await Promise.all(ids.map(api.getExercise));
    return { template, exercises };
  }, [api, id]);
  const resource = useResource(load);
  return (
    <>
      {id && <ResourceStatus loading={resource.loading} error={resource.error} reload={resource.reload} />}
      {(!id || resource.data) && (
        <TemplateDraft initial={resource.data ?? undefined} busy={mutation.busy || !!resource.error}
          onSave={body => void mutation.run(async () => {
            if (id) await api.updateTemplate(id, body);
            else await api.createTemplate(body);
            router.replace('/workouts');
          })} />
      )}
      <FormMessage message={mutation.error} />
    </>
  );
}
