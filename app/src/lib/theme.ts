// Console (dark) is the default look; Paper is the light one (see app.css).
export type Theme = 'console' | 'paper';

export const savedTheme = (): Theme => (localStorage.getItem('theme') === 'paper' ? 'paper' : 'console');

export function applyTheme(theme: Theme) {
  if (theme === 'paper') document.documentElement.dataset.theme = 'light';
  else delete document.documentElement.dataset.theme;
}
