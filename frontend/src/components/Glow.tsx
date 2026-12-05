import Svg, { Defs, RadialGradient, Rect, Stop } from 'react-native-svg';
import { StyleSheet, View } from 'react-native';

export function Glow({ id, color, opacity, top = '35%' }: {
  id: string; color: string; opacity: number; top?: string;
}) {
  return (
    <View pointerEvents="none" style={StyleSheet.absoluteFill} accessible={false}>
      <Svg width="100%" height="100%">
        <Defs>
          <RadialGradient id={id} cx="85%" cy={top} rx="50%" ry="85%">
            <Stop offset="0%" stopColor={color} stopOpacity={opacity} />
            <Stop offset="100%" stopColor={color} stopOpacity={0} />
          </RadialGradient>
        </Defs>
        <Rect width="100%" height="100%" fill={`url(#${id})`} />
      </Svg>
    </View>
  );
}
