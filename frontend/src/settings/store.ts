/**
 * Хранилище настроек — localStorage.
 */

export type Theme = 'system' | 'dark' | 'light';
export type ThemePreset = 'default' | 'aurora' | 'sunset' | 'ocean' | 'mono';
export type Accent = 'red' | 'blue' | 'green' | 'orange' | 'purple' | 'gold';
export type FontSize = 'small' | 'medium' | 'large';
export type Density = 'compact' | 'normal' | 'spacious';
export type Radius = 'sharp' | 'normal' | 'round';
export type Animations = 'on' | 'off';
export type Background = 'asphalt' | 'coal' | 'graphite';
export type Halloween = 'on' | 'off';
export type Winter = 'on' | 'off';

export interface Settings {
  theme: Theme;
  preset: ThemePreset;
  accent: Accent;
  fontSize: FontSize;
  density: Density;
  radius: Radius;
  animations: Animations;
  background: Background;
  halloween: Halloween;
  winter: Winter;
}

export const DEFAULT_SETTINGS: Settings = {
  theme: 'system',
  preset: 'default',
  accent: 'red',
  fontSize: 'medium',
  density: 'normal',
  radius: 'normal',
  animations: 'on',
  background: 'asphalt',
  halloween: 'off',
  winter: 'off',
};

export const ACCENTS: Record<Accent, { color: string; hover: string; soft: string; text: string; label: string }> = {
  red:    { color: '#e10600', hover: '#ff1801', soft: 'rgba(225, 6, 0, 0.15)',    text: '#b91c1c', label: '🔴 Красный' },
  blue:   { color: '#3b82f6', hover: '#60a5fa', soft: 'rgba(59, 130, 246, 0.15)', text: '#1d4ed8', label: '🔵 Синий' },
  green:  { color: '#22c55e', hover: '#4ade80', soft: 'rgba(34, 197, 94, 0.15)',  text: '#15803d', label: '🟢 Зелёный' },
  orange: { color: '#f97316', hover: '#fb923c', soft: 'rgba(249, 115, 22, 0.15)', text: '#c2410c', label: '🟠 Оранжевый' },
  purple: { color: '#8b5cf6', hover: '#a78bfa', soft: 'rgba(139, 92, 246, 0.15)', text: '#6d28d9', label: '🟣 Фиолетовый' },
  gold:   { color: '#d4a017', hover: '#eab308', soft: 'rgba(212, 160, 23, 0.15)', text: '#a16207', label: '🟡 Золотой' },
};

export const THEME_PRESETS: Record<ThemePreset, { label: string; color: string; secondary: string }> = {
  default: { label: 'Классика', color: 'var(--accent)', secondary: 'var(--blue)' },
  aurora: { label: 'Аврора', color: '#8b5cf6', secondary: '#22d3ee' },
  sunset: { label: 'Закат', color: '#f97316', secondary: '#ef4444' },
  ocean: { label: 'Океан', color: '#3b82f6', secondary: '#22c55e' },
  mono: { label: 'Монохром', color: '#a0a0a0', secondary: '#666666' },
};

export const FONT_SIZES: Record<FontSize, string> = {
  small: '13px',
  medium: '15px',
  large: '17px',
};

export const DENSITIES: Record<Density, { space: string; spaceSm: string; spaceLg: string }> = {
  compact:  { space: '10px', spaceSm: '6px',  spaceLg: '16px' },
  normal:   { space: '16px', spaceSm: '8px',  spaceLg: '24px' },
  spacious: { space: '22px', spaceSm: '12px', spaceLg: '32px' },
};

export const RADII: Record<Radius, { radius: string; sm: string; lg: string }> = {
  sharp:  { radius: '4px',  sm: '2px',  lg: '6px'  },
  normal: { radius: '10px', sm: '6px',  lg: '16px' },
  round:  { radius: '18px', sm: '12px', lg: '24px' },
};

export const BACKGROUNDS: Record<Background, { bg: string; bg2: string; bg3: string }> = {
  asphalt:  { bg: '#101114', bg2: '#17191e', bg3: '#1d2026' },
  coal:     { bg: '#0c0d10', bg2: '#141519', bg3: '#1a1c21' },
  graphite: { bg: '#14161a', bg2: '#1b1e24', bg3: '#22262d' },
};

const STORAGE_KEY = 'vm_settings';

export function loadSettings(): Settings {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (raw) {
      return { ...DEFAULT_SETTINGS, ...JSON.parse(raw) };
    }
  } catch {
    // ignore
  }
  return { ...DEFAULT_SETTINGS };
}

export function saveSettings(s: Settings): void {
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(s));
  } catch {
    // ignore
  }
}

export function applySettings(s: Settings): void {
  const root = document.documentElement;
  const accent = ACCENTS[s.accent] || ACCENTS.red;
  const preset = THEME_PRESETS[s.preset] || THEME_PRESETS.default;
  let activeAccent = accent.color;
  let activeHover = accent.hover;
  let activeText = accent.text;

  root.style.setProperty('--accent', accent.color);
  root.style.setProperty('--accent-hover', accent.hover);
  root.style.setProperty('--accent-soft', accent.soft);
  root.style.setProperty(
    '--bg-gradient',
    `radial-gradient(ellipse at 50% -10%, color-mix(in srgb, ${preset.color} 10%, transparent) 0%, transparent 58%), radial-gradient(ellipse at 100% 100%, color-mix(in srgb, ${preset.secondary} 5%, transparent) 0%, transparent 50%)`,
  );
  root.style.setProperty('--glass-bg', 'color-mix(in srgb, var(--bg-2) 88%, transparent)');
  root.style.setProperty('--glass-border', 'color-mix(in srgb, var(--text) 12%, transparent)');

  let theme: 'dark' | 'light' = 'dark';
  if (s.theme === 'system') {
    theme = window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
  } else {
    theme = s.theme;
  }
  document.documentElement.dataset.theme = theme;

  root.style.setProperty('--font-size-base', FONT_SIZES[s.fontSize] || FONT_SIZES.medium);

  const d = DENSITIES[s.density] || DENSITIES.normal;
  root.style.setProperty('--space', d.space);
  root.style.setProperty('--space-sm', d.spaceSm);
  root.style.setProperty('--space-lg', d.spaceLg);

  const r = RADII[s.radius] || RADII.normal;
  root.style.setProperty('--radius', r.radius);
  root.style.setProperty('--radius-sm', r.sm);
  root.style.setProperty('--radius-lg', r.lg);

  document.documentElement.dataset.animations = s.animations;

  if (theme === 'dark') {
    const b = BACKGROUNDS[s.background] || BACKGROUNDS.asphalt;
    root.style.setProperty('--bg', b.bg);
    root.style.setProperty('--bg-2', b.bg2);
    root.style.setProperty('--bg-3', b.bg3);
  } else {
    root.style.removeProperty('--bg');
    root.style.removeProperty('--bg-2');
    root.style.removeProperty('--bg-3');
  }

  // ─── Хэллоуин ───
  if (s.halloween === 'on') {
    document.body.classList.add('halloween');
  } else {
    document.body.classList.remove('halloween');
  }

  // ─── Зима (приоритет выше хэллоуина) ───
  if (s.winter === 'on') {
    document.body.classList.add('winter');
    document.body.classList.remove('halloween');

    // Акцент зависит от текущей темы
    if (theme === 'light') {
      activeAccent = '#2c7fb8';
      activeHover = '#4aa8e0';
      activeText = '#1f5f8b';
      root.style.setProperty('--accent', activeAccent);
      root.style.setProperty('--accent-hover', activeHover);
      root.style.setProperty('--accent-soft', 'rgba(44, 127, 184, 0.12)');
    } else {
      activeAccent = '#4aa8e0';
      activeHover = '#7fc8f0';
      activeText = activeHover;
      root.style.setProperty('--accent', activeAccent);
      root.style.setProperty('--accent-hover', activeHover);
      root.style.setProperty('--accent-soft', 'rgba(74, 168, 224, 0.15)');
    }
  } else {
    document.body.classList.remove('winter');
  }

  root.style.setProperty('--accent-text', theme === 'dark' ? activeHover : activeText);
  root.style.setProperty('--accent-gradient', `linear-gradient(135deg, ${activeAccent}, ${activeHover})`);

  // Telegram colors
  if (window.Telegram?.WebApp) {
    try {
      window.Telegram.WebApp.setHeaderColor(activeAccent);
      window.Telegram.WebApp.setBackgroundColor(theme === 'dark' ? '#101114' : '#f6f7f9');
    } catch {
      // ignore
    }
  }
           } 
