import { Link, type Href } from 'expo-router';
import type { ComponentProps } from 'react';
import { Pressable, type PressableProps } from 'react-native';

function LinkTarget({
  interactionStyle, ...props
}: ComponentProps<typeof Pressable> & { interactionStyle: PressableProps['style'] }) {
  // Expo Router's slot merges its style prop as an object.
  return <Pressable {...props} style={interactionStyle} />;
}

export function RoutedPressable({
  href, style, ...props
}: PressableProps & { href?: Href }) {
  return href ? (
    <Link href={href} asChild>
      <LinkTarget {...props} interactionStyle={style} />
    </Link>
  ) : (
    <Pressable {...props} style={style} />
  );
}
