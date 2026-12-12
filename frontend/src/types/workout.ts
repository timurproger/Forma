export type WorkoutStatus = 'planned' | 'completed' | 'cancelled';
export type MeasurementType = 'reps' | 'time';

export type WorkoutDraft = { name: string; scheduled_at: string };
export type Workout = WorkoutDraft & {
  id: string;
  user_id: string;
  created_at: string;
  completed_at: string | null;
  status: WorkoutStatus;
};
export type WorkoutFilters = { status?: WorkoutStatus; date_from?: string; date_to?: string };
export type HistoryWorkout = { workout: Workout; exerciseCount: number };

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
export type ExerciseSet = {
  set_number: number;
  weight_kg: string | null;
  id: string;
  workout_exercise_id: string;
  repetitions: number | null;
  duration_seconds: number | null;
};
export type ExerciseDetail = WorkoutExercise & { exercise: Exercise; sets: ExerciseSet[] };
