import { useViewportWidth } from '../theme/useViewportWidth';
import { RefreshControl, ScrollView, StyleSheet, type StyleProp, type ViewStyle } from 'react-native';
import type { ComponentRef, PropsWithChildren, Ref } from 'react';
import { layout } from '../theme/tokens';

export function Screen({ children, contentStyle, refreshing = false, onRefresh, scrollRef }: PropsWithChildren<{
  scrollRef?: Ref<ComponentRef<typeof ScrollView>>;
  refreshing?: boolean;
  onRefresh?: () => void;
  contentStyle?: StyleProp<ViewStyle>;
}>) {
  const width = useViewportWidth();
  const paddingHorizontal = width <= layout.compact ? 15 : width < layout.desktop ? 20 : width <= layout.wide ? 28 : 44;
  const paddingTop = width <= layout.compact ? 22 : width < layout.desktop ? 24 : width <= layout.wide ? 29 : 35;
  return (
    <ScrollView
      ref={scrollRef}
      style={styles.scroll}
      contentContainerStyle={[styles.content, { paddingHorizontal, paddingTop }, contentStyle]}
      refreshControl={onRefresh ? <RefreshControl refreshing={refreshing} onRefresh={onRefresh} /> : undefined}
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
