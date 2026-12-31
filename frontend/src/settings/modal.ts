import {
  ACCENTS,
  DEFAULT_SETTINGS,
  FONT_FAMILIES,
  THEME_PRESETS,
  applySettings,
  loadSettings,
  saveSettings,
} from './store';
import { toggleTelegramFullscreen } from '@/core/telegram';

import type { Accent, FontFamily, Settings, ThemePreset } from './store';

export class SettingsModal {
  private overlay: HTMLElement;
  private content: HTMLElement;
  private settings: Settings;
  private onUpdate: (s: Settings) => void;

  constructor(onUpdate?: (s: Settings) => void) {
    this.settings = loadSettings();
    this.onUpdate = onUpdate ?? (() => {});

    this.overlay = document.createElement('div');
    this.overlay.className = 'settings-overlay';

    const modal = document.createElement('div');
    modal.className = 'settings-modal';

    const handle = document.createElement('div');
    handle.className = 'settings-handle';

    this.content = document.createElement('div');

    modal.appendChild(handle);
    modal.appendChild(this.content);
    this.overlay.appendChild(modal);
    document.body.appendChild(this.overlay);

    this.overlay.addEventListener('click', (e) => {
      if (e.target === this.overlay) this.close();
    });
  }

  open(): void {
    this.settings = loadSettings();
    this.render();
    this.overlay.classList.add('visible');
  }

  close(): void {
    this.overlay.classList.remove('visible');
  }

  private set<K extends keyof Settings>(key: K, value: Settings[K]): void {
    this.settings[key] = value;
    if (key === 'preset') {
      this.settings.accent = THEME_PRESETS[value as ThemePreset].accent;
    }
    saveSettings(this.settings);
    applySettings(this.settings);
    this.onUpdate(this.settings);
    this.render();
  }

  private render(): void {
    const s = this.settings;
    const telegram = window.Telegram?.WebApp;
    const fullscreenSupported = typeof telegram?.requestFullscreen === 'function'
      || typeof telegram?.exitFullscreen === 'function';
    const fontOptions = (key: 'fontHead' | 'fontBody'): string =>
      (Object.keys(FONT_FAMILIES) as FontFamily[])
        .map((font) => this.option(key, font, FONT_FAMILIES[font].label))
        .join('');

    this.content.innerHTML = `
      <div class="settings-header">
        <div>
          <div class="settings-title">
            <iconify-icon icon="lucide:settings" width="20" height="20"></iconify-icon>
            Настройки
          </div>
          <div class="settings-subtitle">Внешний вид и поведение</div>
        </div>
        <button class="settings-close" id="settings-close" type="button" aria-label="Закрыть">
          <iconify-icon icon="lucide:x" width="18" height="18"></iconify-icon>
        </button>
      </div>

      <div class="settings-section">
        <div class="settings-section-title">Оформление</div>
        ${this.row('Тема', `
          <div class="setting-options">
            ${this.option('theme', 'system', 'Системная')}
            ${this.option('theme', 'dark', 'Тёмная')}
            ${this.option('theme', 'light', 'Светлая')}
          </div>
        `)}
        ${this.row('Акцент', `
          <div class="accent-options">
            ${(Object.keys(ACCENTS) as Accent[]).map((a) => `
              <div class="accent-dot ${s.accent === a ? 'active' : ''}"
                   data-accent="${a}"
                   style="background: ${ACCENTS[a].color};"
                   title="${String(ACCENTS[a].color)}">
              </div>
            `).join('')}
          </div>
        `)}
        ${this.row('Арт-тема', `
          <div class="setting-options">
            ${(Object.keys(THEME_PRESETS) as ThemePreset[]).map((preset) =>
              this.option('preset', preset, THEME_PRESETS[preset].label),
            ).join('')}
          </div>
        `, (THEME_PRESETS[s.preset] || THEME_PRESETS.default).description)}
      </div>

      <div class="settings-section">
        <div class="settings-section-title">Типографика</div>
        ${this.row('Размер', `
          <div class="setting-options">
            ${this.option('fontSize', 'small', 'S')}
            ${this.option('fontSize', 'medium', 'M')}
            ${this.option('fontSize', 'large', 'L')}
          </div>
        `)}
        ${this.row('Главный экран', `
          <div class="setting-options font-options">${fontOptions('fontHead')}</div>
        `)}
        ${this.row('Подписи', `
          <div class="setting-options font-options">${fontOptions('fontBody')}</div>
        `)}
      </div>

      <div class="settings-section">
        <div class="settings-section-title">Интерфейс</div>
        ${this.row('Плотность', `
          <div class="setting-options">
            ${this.option('density', 'compact', 'Компактно')}
            ${this.option('density', 'normal', 'Обычно')}
            ${this.option('density', 'spacious', 'Просторно')}
          </div>
        `)}
        ${this.row('Скругления', `
          <div class="setting-options">
            ${this.option('radius', 'sharp', 'Острые')}
            ${this.option('radius', 'normal', 'Обычные')}
            ${this.option('radius', 'round', 'Круглые')}
          </div>
        `)}
        ${this.row('Навигация', `
          <div class="setting-options">
            ${this.option('navStyle', 'glass', 'Liquid Glass')}
            ${this.option('navStyle', 'solid', 'Обычная')}
          </div>
        `)}
      </div>

      <div class="settings-section">
        <div class="settings-section-title">Эффекты</div>
        ${this.row('Анимации', `
          <div class="setting-options">
            ${this.option('animations', 'on', 'Вкл')}
            ${this.option('animations', 'off', 'Выкл')}
          </div>
        `)}
        ${this.row('Зима', `
          <div class="setting-options">
            ${this.option('winter', 'off', 'Выкл')}
            ${this.option('winter', 'on', 'Вкл')}
          </div>
        `)}
        ${this.row('Хэллоуин', `
          <div class="setting-options">
            ${this.option('halloween', 'off', 'Выкл')}
            ${this.option('halloween', 'on', 'Вкл')}
          </div>
        `)}
      </div>

      ${telegram ? `
      <div class="settings-section">
        <div class="settings-section-title">Telegram</div>
        ${this.row('Fullscreen', `
          <div class="setting-options">
            <button class="setting-option" id="settings-fullscreen" type="button" ${fullscreenSupported ? '' : 'disabled'}>
              Полный экран
            </button>
          </div>
        `, fullscreenSupported ? 'Mini App без панели Telegram' : 'Доступно в Telegram Bot API 8.0+')}
        ${this.row('Приложение', `
          <div class="setting-options">
            <button class="setting-option settings-close-app" id="settings-close-app" type="button">Закрыть</button>
          </div>
        `)}
      </div>
      ` : ''}

      <button class="settings-reset" id="settings-reset" type="button">
        <iconify-icon icon="lucide:rotate-ccw" width="16" height="16"></iconify-icon>
        Сбросить
      </button>
    `;

    this.content.querySelector('#settings-close')?.addEventListener('click', () => this.close());
    this.content.querySelector('#settings-fullscreen')?.addEventListener('click', () => {
      toggleTelegramFullscreen();
    });
    this.content.querySelector('#settings-close-app')?.addEventListener('click', () => {
      window.Telegram?.WebApp.close();
      this.close();
    });

    this.content.querySelectorAll<HTMLElement>('.setting-option').forEach((btn) => {
      btn.addEventListener('click', () => {
        const key = btn.dataset.key as keyof Settings;
        const value = btn.dataset.value;
        if (key && value) {
          this.set(key, value as never);
        }
      });
    });

    this.content.querySelectorAll<HTMLElement>('.accent-dot').forEach((dot) => {
      dot.addEventListener('click', () => {
        const accent = dot.dataset.accent;
        if (accent) {
          this.set('accent', accent as Accent);
        }
      });
    });

    this.content
      .querySelector('#settings-reset')
      ?.addEventListener('click', () => {
        this.settings = { ...DEFAULT_SETTINGS };
        saveSettings(this.settings);
        applySettings(this.settings);
        this.onUpdate(this.settings);
        this.render();
      });
  }

  private row(label: string, control: string, description = ''): string {
    return `
      <div class="setting-row">
        <div class="setting-row-copy">
          <div class="setting-label">${label}</div>
          ${description ? `<div class="setting-description">${description}</div>` : ''}
        </div>
        <div class="setting-row-control">${control}</div>
      </div>
    `;
  }

  private option(key: keyof Settings, value: string, label: string): string {
    const current = this.settings[key];
    const active = current === value ? 'active' : '';
    return `
      <button class="setting-option ${active}"
              type="button"
              data-key="${String(key)}"
              data-value="${value}">
        ${label}
      </button>
    `;
  }
}
