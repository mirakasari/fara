import { useColorScheme } from 'react-native';

const palettes = {
  light: { bg: '#f6f7f5', card: '#ffffff', text: '#1d2521', muted: '#5b6761', line: '#d9dfda', accent: '#17694a', onAccent: '#ffffff', error: '#b3261e' },
  dark: { bg: '#141816', card: '#1e2421', text: '#e8edea', muted: '#a0ada6', line: '#343d38', accent: '#7acca6', onAccent: '#10231a', error: '#ff9d94' },
};

export const usePalette = () => palettes[useColorScheme() === 'dark' ? 'dark' : 'light'];
