import type { TemplateSetFields } from '../api/workoutPlanning';
import { Input } from '../components/Input';

export function PlanSetInputs({ fields, busy, onChange }: {
  fields: TemplateSetFields; busy: boolean; onChange: (next: TemplateSetFields) => void;
}) {
  return (
    <>
      <Input label="Повторения" value={fields.repetitions} keyboardType="number-pad" editable={!busy}
        onChangeText={repetitions => onChange({ ...fields, repetitions })} />
      <Input label="Длительность (секунды)" value={fields.duration_seconds} keyboardType="number-pad" editable={!busy}
        onChangeText={duration_seconds => onChange({ ...fields, duration_seconds })} />
      <Input label="Вес (кг)" value={fields.weight_kg} keyboardType="decimal-pad" editable={!busy}
        onChangeText={weight_kg => onChange({ ...fields, weight_kg })} />
    </>
  );
}
