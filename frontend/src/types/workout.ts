export type WorkoutStatus = 'planned' | 'completed' | 'cancelled';
export type MeasurementType = 'reps' | 'time';

export type WorkoutDraft = { name: string; scheduled_at: string };
export type WorkoutCreateDraft = WorkoutDraft & { user_id?: string };
export type WorkoutFromTemplateDraft = { template_id: string; scheduled_at: string; user_id?: string };
export type Workout = WorkoutDraft & {
  id: string;
  user_id: string;
  created_at: string;
  completed_at: string | null;
  status: WorkoutStatus;
};
export type WorkoutFilters = { status?: WorkoutStatus; date_from?: string; date_to?: string };
export type HistoryWorkout = { workout: Workout; exerciseCount: number };

export type TemplateSetDraft = {
  repetitions: number | null;
  weight_kg: string | null;
  duration_seconds: number | null;
};
export type WorkoutTemplateDraft = {
  name: string;
  exercises: { exercise_id: string; sets: TemplateSetDraft[] }[];
};
export type WorkoutTemplate = {
  id: string;
  user_id: string;
  name: string;
  created_at: string;
  updated_at: string;
  exercises: {
    id: string;
    exercise_id: string;
    position: number;
    sets: (TemplateSetDraft & { id: string; set_number: number })[];
  }[];
};

export type ExerciseDraft = { name: string; muscle_group: string; measurement_type: MeasurementType };
export type Exercise = ExerciseDraft & { id: string };
export type ExerciseFilters = { search?: string; muscle_group?: string; measurement_type?: MeasurementType };

export type WorkoutExercise = {
  id: string;
  workout_id: string;
  exercise_id: string;
  position: number;
  notes: string | null;
};
export type SetDraft = {
  set_number: number;
  weight_kg: string | null;
} & (
  | { repetitions: number; duration_seconds?: null }
  | { duration_seconds: number; repetitions?: null }
);
export type WorkoutSetRead = {
  set_number: number;
  weight_kg: string | null;
  id: string;
  repetitions: number | null;
  duration_seconds: number | null;
};
export type PlannedSetDraft = TemplateSetDraft & { set_number: number };
export type WorkoutExercisePlanPatch = {
  position?: number;
  notes?: string | null;
  planned_sets?: PlannedSetDraft[];
};
export type ExerciseSet = WorkoutSetRead & { workout_exercise_id: string };
export type WorkoutExerciseDetailRead = Omit<WorkoutExercise, 'workout_id'> & {
  planned_sets: WorkoutSetRead[];
  sets: WorkoutSetRead[];
};
export type WorkoutDetailRead = Workout & {
  template_id: string | null;
  created_by_id: string | null;
  exercises: WorkoutExerciseDetailRead[];
};
export type ExerciseDetail = WorkoutExerciseDetailRead & { workout_id: string; exercise: Exercise };
export type TrainerWorkoutPlan = Pick<Workout, 'id' | 'user_id' | 'name' | 'scheduled_at'> & {
  created_by_id: string | null;
  template_id: string | null;
  status: WorkoutStatus;
  exercises: Omit<WorkoutExerciseDetailRead, 'sets'>[];
};
