import { Platform, StyleSheet } from 'react-native';

export const light = {
  background: '#f5f7f6', panel: '#ffffff', panel2: '#f7f9f8', panel3: '#eaf1eb',
  line: '#e1e7e4', cardBorder: '#e3e9e5', text: '#1a2620', muted: '#718079',
  accent: '#a8f46a', accentBorder: '#9bec65', accentText: '#142410',
  highlight: '#458b25', link: '#387819', sidebar: '#ffffff',
  sidebarCard: '#f3faef', activeBg: '#dffbca', activeText: '#235512',
  navText: '#56655d', navBg: '#ffffff', navActive: '#34851b',
  emptyBg: '#fafcfb', emptyBorder: '#d8e5db', input: '#fafcfb',
  button: '#f8faf9', buttonBorder: '#dbe5df',
  dayOutside: '#f6f8f6', dayText: '#485a4d',
  glow: '#b1ef8e', glowOpacity: 0.21, loginGlow: '#d9f9cc',
};

export const dark: typeof light = {
  background: '#10121b', panel: '#191c28', panel2: '#202431', panel3: '#282e3a',
  line: '#313645', cardBorder: '#292e3b', text: '#f5f7f9', muted: '#9299ab',
  accent: '#abf579', accentBorder: '#abf579', accentText: '#171a1e',
  highlight: '#abf579', link: '#abf579', sidebar: '#151822',
  sidebarCard: '#242a34', activeBg: '#a8f27718', activeText: '#abf579',
  navText: '#a5acbe', navBg: '#191d28', navActive: '#abf579',
  emptyBg: '#20253070', emptyBorder: '#465063', input: '#151b26',
  button: '#232735', buttonBorder: '#313645',
  dayOutside: '#181b25', dayText: '#c2c8d3',
  glow: '#b1ef8e', glowOpacity: 0.16, loginGlow: '#324332',
};

export const spacing = { xs: 5, sm: 8, md: 12, lg: 18, xl: 23, section: 20 };
export const radius = { input: 11, button: 12, nav: 13, empty: 14, card: 20, compactCard: 17 };
export const layout = {
  compact: 710, stackedHero: 420, desktop: 941, wide: 1160,
  sidebar: 264, maxWidth: 1600,
};
export const systemFont = Platform.select({
  web: 'Inter, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif',
  default: undefined,
});

export const typography = StyleSheet.create({
  body: { fontSize: 15, lineHeight: 22 },
  caption: { fontSize: 13, lineHeight: 19 },
  small: { fontSize: 11, lineHeight: 15 },
  eyebrow: { fontSize: 11, lineHeight: 16, letterSpacing: 2.2, fontWeight: '700' },
  title: { fontSize: 30, lineHeight: 36, letterSpacing: -1.25, fontWeight: '800' },
  heading: { fontSize: 22, lineHeight: 27, letterSpacing: -0.7, fontWeight: '800' },
  section: { fontSize: 17, lineHeight: 23, letterSpacing: -0.25, fontWeight: '700' },
});
