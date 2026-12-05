import AsyncStorage from '@react-native-async-storage/async-storage';
import { createContext, useContext, useEffect, useState, type PropsWithChildren } from 'react';
import { dark, light } from './tokens';

type ThemeName = 'light' | 'dark';
type Theme = { mode: ThemeName; colors: typeof light; toggle: () => void };
const ThemeContext = createContext<Theme | null>(null);
const themeKey = 'forma-theme';

export function ThemeProvider({ children }: PropsWithChildren) {
  const [mode, setMode] = useState<ThemeName>('light');

  useEffect(() => {
    let active = true;
    void AsyncStorage.getItem(themeKey).then((value) => {
      if (active && (value === 'light' || value === 'dark')) setMode(value);
    }).catch(() => undefined);
    return () => { active = false; };
  }, []);

  function toggle() {
    const next = mode === 'light' ? 'dark' : 'light';
    setMode(next);
    void AsyncStorage.setItem(themeKey, next).catch(() => undefined);
  }

  return (
    <ThemeContext.Provider value={{ mode, colors: mode === 'dark' ? dark : light, toggle }}>
      {children}
    </ThemeContext.Provider>
  );
}

export function useTheme() {
  const theme = useContext(ThemeContext);
  if (!theme) throw new Error('ThemeProvider is required');
  return theme;
}
