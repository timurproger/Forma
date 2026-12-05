import { SvgXml } from 'react-native-svg';

// Static requires let Metro bundle the original SVGs for all Expo targets.
const diagrams: Record<string, string> = {
  'barbell-squat': require('../../static/exercises/barbell-squat.svg'),
  'bench-press': require('../../static/exercises/bench-press.svg'),
  'bicep-curl': require('../../static/exercises/bicep-curl.svg'),
  'bodyweight-squat': require('../../static/exercises/bodyweight-squat.svg'),
  'burpees': require('../../static/exercises/burpees.svg'),
  'crunches': require('../../static/exercises/crunches.svg'),
  'custom': require('../../static/exercises/custom.svg'),
  'deadlift': require('../../static/exercises/deadlift.svg'),
  'dumbbell-press': require('../../static/exercises/dumbbell-press.svg'),
  'dumbbell-row': require('../../static/exercises/dumbbell-row.svg'),
  'glute-bridge': require('../../static/exercises/glute-bridge.svg'),
  'lat-pulldown': require('../../static/exercises/lat-pulldown.svg'),
  'lateral-raise': require('../../static/exercises/lateral-raise.svg'),
  'leg-press': require('../../static/exercises/leg-press.svg'),
  'lunges': require('../../static/exercises/lunges.svg'),
  'plank': require('../../static/exercises/plank.svg'),
  'pullups': require('../../static/exercises/pullups.svg'),
  'pushups': require('../../static/exercises/pushups.svg'),
  'romanian-deadlift': require('../../static/exercises/romanian-deadlift.svg'),
  'seated-press': require('../../static/exercises/seated-press.svg'),
  'tricep-extension': require('../../static/exercises/tricep-extension.svg'),
};

export function ExerciseDiagram({ slug = 'custom' }: { slug?: string }) {
  const xml = diagrams[slug] ?? diagrams.custom;
  return <SvgXml xml={xml.replace(' role="img" aria-label="Схема упражнения"', '')}
    width={80} height={60} pointerEvents="none" />;
}
