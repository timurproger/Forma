import { useViewportWidth } from '../theme/useViewportWidth';
import { ScrollView, StyleSheet, type StyleProp, type ViewStyle } from 'react-native';
import type { PropsWithChildren } from 'react';
import { layout } from '../theme/tokens';

export function Screen({ children, contentStyle }: PropsWithChildren<{
  contentStyle?: StyleProp<ViewStyle>;
}>) {
  const width = useViewportWidth();
  const paddingHorizontal = width <= layout.compact ? 15 : width < layout.desktop ? 20 : width <= layout.wide ? 28 : 44;
  const paddingTop = width <= layout.compact ? 22 : width < layout.desktop ? 24 : width <= layout.wide ? 29 : 35;
  return (
    <ScrollView
      style={styles.scroll}
      contentContainerStyle={[styles.content, { paddingHorizontal, paddingTop }, contentStyle]}
      keyboardShouldPersistTaps="handled"
      keyboardDismissMode="on-drag"
    >
      {children}
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  scroll: { flex: 1, minWidth: 0 },
  content: {
    width: '100%', maxWidth: layout.maxWidth, alignSelf: 'center',
    paddingBottom: 36, flexGrow: 1,
  },
});
