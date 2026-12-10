import { Platform } from 'react-native';
import Svg, { Circle, Path, Rect } from 'react-native-svg';

const paths = {
  home: 'm3 10 9-7 9 7v10a1 1 0 0 1-1 1h-5v-7H9v7H4a1 1 0 0 1-1-1z',
  dumbbell: 'm6.5 6.5 11 11M5 4l-1 1a2 2 0 0 0 0 3l3-3a2 2 0 0 0-3 0l-1 1m14 14 1-1a2 2 0 0 0 0-3l3-3a2 2 0 0 0-3 0l-1 1M8 8l8 8M4 8 8 4M16 20l4-4',
  calendar: 'M16 3v4M8 3v4M3 10h18',
  chart: 'M3 3v18h18M7 16l4-5 4 3 5-8',
  coach: 'M4 20v-2a4 4 0 0 1 4-4h5a4 4 0 0 1 4 4v2M19 11v6m-3-3h6',
  settings: 'M19.4 15a1.7 1.7 0 0 0 .35 1.9l.1.1-2 2-.1-.1a1.7 1.7 0 0 0-1.9-.35 1.7 1.7 0 0 0-1 1.55V21h-3v-.9A1.7 1.7 0 0 0 10.85 18.5 1.7 1.7 0 0 0 9 18.8l-.1.1-2-2 .1-.1a1.7 1.7 0 0 0 .35-1.9A1.7 1.7 0 0 0 5.8 14H5v-3h.8a1.7 1.7 0 0 0 1.55-.95L6.9 8l2-2 .1.1a1.7 1.7 0 0 0 1.9.35A1.7 1.7 0 0 0 12 4.9V4h3v.9a1.7 1.7 0 0 0 .95 1.55L18 6l2 2-.1.1a1.7 1.7 0 0 0-.35 1.9A1.7 1.7 0 0 0 21 11h.5v3H21a1.7 1.7 0 0 0-1.6 1z',
  plus: 'M12 5v14M5 12h14',
  arrow: 'm9 18 6-6-6-6',
  left: 'm15 18-6-6 6-6',
  check: 'm4 12 5 5L20 6',
  sun: 'M12 2v2m0 16v2M4.93 4.93l1.42 1.42m11.3 11.3 1.42 1.42M2 12h2m16 0h2M4.93 19.07l1.42-1.42m11.3-11.3 1.42-1.42',
  moon: 'M20.5 14A9 9 0 0 1 10 3.5 9 9 0 1 0 20.5 14z',
} as const;

export type IconName = keyof typeof paths;

export function Icon({ name, color, size = 19 }: {
  name: IconName; color: string; size?: number;
}) {
  const stroke = { stroke: color, strokeWidth: 1.9, fill: 'none' } as const;
  const accessibility = Platform.OS === 'web' ? { 'aria-hidden': true } : { accessible: false };
  return (
    <Svg width={size} height={size} viewBox="0 0 24 24" {...accessibility}>
      {name === 'calendar' && <Rect {...stroke} x={3} y={5} width={18} height={16} rx={2} />}
      {name === 'settings' && <Circle {...stroke} cx={12} cy={12} r={3} />}
      {name === 'coach' && <Circle {...stroke} cx={10.5} cy={7} r={3} />}
      {name === 'sun' && <Circle {...stroke} cx={12} cy={12} r={4} />}
      <Path {...stroke} strokeLinecap="round" strokeLinejoin="round" d={paths[name]} />
    </Svg>
  );
}
