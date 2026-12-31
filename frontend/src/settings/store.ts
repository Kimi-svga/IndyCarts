/**
 * Хранилище настроек — localStorage.
 */

export type Theme = 'system' | 'dark' | 'light';
export type ThemePreset = 'default' | 'aurora' | 'sunset' | 'ocean' | 'mono';
export type Accent = 'red' | 'blue' | 'green' | 'orange' | 'purple' | 'gold' | 'mono';
export type FontSize = 'small' | 'medium' | 'large';
export type Density = 'compact' | 'normal' | 'spacious';
export type Radius = 'sharp' | 'normal' | 'round';
export type Animations = 'on' | 'off';
export type Halloween = 'on' | 'off';
export type Winter = 'on' | 'off';
export type FontFamily = 'unbounded' | 'onest' | 'manrope' | 'inter' | 'system';
export type NavStyle = 'glass' | 'solid';

export interface ThemePalette {
  bg: string;
  bg2: string;
  bg3: string;
  text: string;
  textDim: string;
  textMute: string;
  line: string;
  line2: string;
  glass: string;
  glassBorder: string;
  ambient: string;
  ambientSecondary: string;
}

export interface ThemePresetDefinition {
  label: string;
  description: string;
  accent: Accent;
  dark: ThemePalette;
  light: ThemePalette;
}

export interface Settings {
  theme: Theme;
  preset: ThemePreset;
  accent: Accent;
  fontSize: FontSize;
  fontHead: FontFamily;
  fontBody: FontFamily;
  navStyle: NavStyle;
  density: Density;
  radius: Radius;
  animations: Animations;
  halloween: Halloween;
  winter: Winter;
}

export const DEFAULT_SETTINGS: Settings = {
  theme: 'system',
  preset: 'default',
  accent: 'red',
  fontSize: 'medium',
  fontHead: 'unbounded',
  fontBody: 'onest',
  navStyle: 'glass',
  density: 'normal',
  radius: 'normal',
  animations: 'on',
  halloween: 'off',
  winter: 'off',
};

export const FONT_FAMILIES: Record<FontFamily, { label: string; stack: string }> = {
  unbounded: { label: 'Unbounded', stack: "'Unbounded', sans-serif" },
  onest: { label: 'Onest', stack: "'Onest', sans-serif" },
  manrope: { label: 'Manrope', stack: "'Manrope', sans-serif" },
  inter: { label: 'Inter', stack: "'Inter', sans-serif" },
  system: { label: 'Системный', stack: "system-ui, -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif" },
};

export const ACCENTS: Record<Accent, { color: string; hover: string; soft: string; text: string; darkText: string; label: string }> = {
  red:    { color: '#e10600', hover: '#ff1801', soft: 'rgba(225, 6, 0, 0.15)',    text: '#b91c1c', darkText: '#ff8a80', label: 'Красный' },
  blue:   { color: '#3b82f6', hover: '#60a5fa', soft: 'rgba(59, 130, 246, 0.15)', text: '#1d4ed8', darkText: '#93c5fd', label: 'Синий' },
  green:  { color: '#22c55e', hover: '#4ade80', soft: 'rgba(34, 197, 94, 0.15)',  text: '#166534', darkText: '#86efac', label: 'Зелёный' },
  orange: { color: '#f97316', hover: '#fb923c', soft: 'rgba(249, 115, 22, 0.15)', text: '#9a3412', darkText: '#fdba74', label: 'Оранжевый' },
  purple: { color: '#8b5cf6', hover: '#a78bfa', soft: 'rgba(139, 92, 246, 0.15)', text: '#6d28d9', darkText: '#c4b5fd', label: 'Фиолетовый' },
  gold:   { color: '#d4a017', hover: '#eab308', soft: 'rgba(212, 160, 23, 0.15)', text: '#854d0e', darkText: '#fde68a', label: 'Золотой' },
  mono:   { color: '#a1a1aa', hover: '#d4d4d8', soft: 'rgba(161, 161, 170, 0.15)', text: '#52525b', darkText: '#e4e4e7', label: 'Монохром' },
};

export const THEME_PRESETS: Record<ThemePreset, ThemePresetDefinition> = {
  default: {
    label: 'Инди',
    description: 'Асфальт, красный акцент и Racing DNA.',
    accent: 'red',
    dark: {
      bg: '#101114', bg2: '#17191e', bg3: '#1d2026',
      text: '#f5f7fb', textDim: '#a7adb8', textMute: '#8a929e',
      line: '#2a2e36', line2: '#363b45',
      glass: 'rgba(23, 25, 30, 0.88)', glassBorder: 'rgba(245, 247, 251, 0.12)',
      ambient: '#e10600', ambientSecondary: '#3b82f6',
    },
    light: {
      bg: '#f6f7f9', bg2: '#ffffff', bg3: '#eef0f3',
      text: '#111418', textDim: '#59616d', textMute: '#626b77',
      line: '#e1e5ea', line2: '#cbd2db',
      glass: 'rgba(255, 255, 255, 0.88)', glassBorder: 'rgba(17, 20, 24, 0.12)',
      ambient: '#e10600', ambientSecondary: '#3b82f6',
    },
  },
  aurora: {
    label: 'Аврора',
    description: 'Полночный синий, фиолет и холодное сияние.',
    accent: 'purple',
    dark: {
      bg: '#080d1a', bg2: '#101a2e', bg3: '#162440',
      text: '#eef4ff', textDim: '#b3c2dc', textMute: '#93a4c2',
      line: '#23344f', line2: '#314967',
      glass: 'rgba(16, 26, 46, 0.88)', glassBorder: 'rgba(167, 139, 250, 0.24)',
      ambient: '#8b5cf6', ambientSecondary: '#22d3ee',
    },
    light: {
      bg: '#f3f6fc', bg2: '#ffffff', bg3: '#e8eef8',
      text: '#101a2e', textDim: '#526581', textMute: '#566b88',
      line: '#d9e2ef', line2: '#c2d0e2',
      glass: 'rgba(255, 255, 255, 0.88)', glassBorder: 'rgba(109, 40, 217, 0.18)',
      ambient: '#8b5cf6', ambientSecondary: '#22d3ee',
    },
  },
  sunset: {
    label: 'Закат',
    description: 'Тёплый сливовый фон и золото заката.',
    accent: 'orange',
    dark: {
      bg: '#170e14', bg2: '#251621', bg3: '#321e2c',
      text: '#fff4ec', textDim: '#d8b9c4', textMute: '#b79aa8',
      line: '#402636', line2: '#57354a',
      glass: 'rgba(37, 22, 33, 0.88)', glassBorder: 'rgba(251, 146, 60, 0.24)',
      ambient: '#f97316', ambientSecondary: '#ef4444',
    },
    light: {
      bg: '#fff7f2', bg2: '#ffffff', bg3: '#f9e9e2',
      text: '#2b1720', textDim: '#765361', textMute: '#805b69',
      line: '#eedbd4', line2: '#dfc2b8',
      glass: 'rgba(255, 255, 255, 0.88)', glassBorder: 'rgba(194, 65, 12, 0.18)',
      ambient: '#f97316', ambientSecondary: '#ef4444',
    },
  },
  ocean: {
    label: 'Океан',
    description: 'Глубокий бирюзовый фон и морской свет.',
    accent: 'blue',
    dark: {
      bg: '#071417', bg2: '#0d2226', bg3: '#12343a',
      text: '#ecfeff', textDim: '#a7d4d8', textMute: '#8fb7bc',
      line: '#1c3c42', line2: '#285159',
      glass: 'rgba(13, 34, 38, 0.88)', glassBorder: 'rgba(96, 165, 250, 0.24)',
      ambient: '#3b82f6', ambientSecondary: '#22c55e',
    },
    light: {
      bg: '#f2fafb', bg2: '#ffffff', bg3: '#e3f2f4',
      text: '#102a2e', textDim: '#4f6f74', textMute: '#526f74',
      line: '#d4e8eb', line2: '#b9d8dd',
      glass: 'rgba(255, 255, 255, 0.88)', glassBorder: 'rgba(29, 78, 216, 0.18)',
      ambient: '#3b82f6', ambientSecondary: '#22c55e',
    },
  },
  mono: {
    label: 'Монохром',
    description: 'Графит, серебро и максимальная сдержанность.',
    accent: 'mono',
    dark: {
      bg: '#0c0c0e', bg2: '#151517', bg3: '#1d1d20',
      text: '#f4f4f5', textDim: '#b4b4bb', textMute: '#a1a1aa',
      line: '#2c2c30', line2: '#3a3a40',
      glass: 'rgba(21, 21, 23, 0.88)', glassBorder: 'rgba(244, 244, 245, 0.14)',
      ambient: '#a1a1aa', ambientSecondary: '#71717a',
    },
    light: {
      bg: '#f5f5f6', bg2: '#ffffff', bg3: '#e9e9ec',
      text: '#18181b', textDim: '#52525b', textMute: '#62626b',
      line: '#e0e0e4', line2: '#c9c9cf',
      glass: 'rgba(255, 255, 255, 0.88)', glassBorder: 'rgba(24, 24, 27, 0.12)',
      ambient: '#a1a1aa', ambientSecondary: '#71717a',
    },
  },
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

function applyPalette(root: HTMLElement, palette: ThemePalette): void {
  const variables: Record<string, string> = {
    '--bg': palette.bg,
    '--bg-2': palette.bg2,
    '--bg-3': palette.bg3,
    '--text': palette.text,
    '--text-dim': palette.textDim,
    '--text-mute': palette.textMute,
    '--line': palette.line,
    '--line-2': palette.line2,
    '--glass-bg': palette.glass,
    '--glass-border': palette.glassBorder,
  };
  Object.entries(variables).forEach(([name, value]) => root.style.setProperty(name, value));
}

export function applySettings(s: Settings): void {
  const root = document.documentElement;
  const preset = THEME_PRESETS[s.preset] || THEME_PRESETS.default;
  const accent = ACCENTS[s.accent] || ACCENTS[preset.accent] || ACCENTS.red;
  let activeAccent = accent.color;
  let activeHover = accent.hover;
  let activeText = accent.text;
  let activeDarkText = accent.darkText;

  let theme: 'dark' | 'light' = 'dark';
  if (s.theme === 'system') {
    theme = window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
  } else {
    theme = s.theme;
  }

  const palette = theme === 'dark' ? preset.dark : preset.light;
  document.documentElement.dataset.theme = theme;
  document.documentElement.dataset.preset = s.preset;
  applyPalette(root, palette);

  root.style.setProperty('--accent', accent.color);
  root.style.setProperty('--accent-hover', accent.hover);
  root.style.setProperty('--accent-soft', accent.soft);
  root.style.setProperty('--font-size-base', FONT_SIZES[s.fontSize] || FONT_SIZES.medium);

  const fontHead = FONT_FAMILIES[s.fontHead] || FONT_FAMILIES.unbounded;
  const fontBody = FONT_FAMILIES[s.fontBody] || FONT_FAMILIES.onest;
  root.style.setProperty('--font-head', fontHead.stack);
  root.style.setProperty('--font-body', fontBody.stack);
  root.dataset.navStyle = s.navStyle === 'solid' ? 'solid' : 'glass';

  const d = DENSITIES[s.density] || DENSITIES.normal;
  root.style.setProperty('--space', d.space);
  root.style.setProperty('--space-sm', d.spaceSm);
  root.style.setProperty('--space-lg', d.spaceLg);

  const r = RADII[s.radius] || RADII.normal;
  root.style.setProperty('--radius', r.radius);
  root.style.setProperty('--radius-sm', r.sm);
  root.style.setProperty('--radius-lg', r.lg);

  document.documentElement.dataset.animations = s.animations;

  if (s.halloween === 'on') {
    document.body.classList.add('halloween');
  } else {
    document.body.classList.remove('halloween');
  }

  if (s.winter === 'on') {
    document.body.classList.add('winter');
    document.body.classList.remove('halloween');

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
      activeDarkText = activeHover;
      root.style.setProperty('--accent', activeAccent);
      root.style.setProperty('--accent-hover', activeHover);
      root.style.setProperty('--accent-soft', 'rgba(74, 168, 224, 0.15)');
    }
  } else {
    document.body.classList.remove('winter');
  }

  root.style.setProperty('--accent-text', theme === 'dark' ? activeDarkText : activeText);

  if (window.Telegram?.WebApp) {
    try {
      window.Telegram.WebApp.setHeaderColor(activeAccent);
      window.Telegram.WebApp.setBackgroundColor(palette.bg);
    } catch {
      // ignore
    }
  }
}
