import type { TelegramSafeAreaInset, TelegramWebApp } from '@/types/telegram';

const SIDES = ['top', 'right', 'bottom', 'left'] as const;

function applyInsets(webApp: TelegramWebApp): void {
  const root = document.documentElement;
  const apply = (prefix: 'safe' | 'content', insets?: TelegramSafeAreaInset): void => {
    if (!insets) return;

    for (const side of SIDES) {
      const variable = prefix === 'safe'
        ? `--tg-safe-area-inset-${side}`
        : `--tg-content-safe-area-inset-${side}`;
      root.style.setProperty(variable, `${insets[side]}px`);
    }
  };

  apply('safe', webApp.safeAreaInset);
  apply('content', webApp.contentSafeAreaInset);
}

function applyState(webApp: TelegramWebApp): void {
  document.documentElement.dataset.tgFullscreen = webApp.isFullscreen ? 'on' : 'off';
  applyInsets(webApp);
}

export function initTelegramFullscreen(): void {
  const webApp = window.Telegram?.WebApp;
  if (!webApp) return;

  const update = (): void => applyState(webApp);
  webApp.onEvent('fullscreenChanged', update);
  webApp.onEvent('safeAreaChanged', update);
  webApp.onEvent('contentSafeAreaChanged', update);
  update();

  if (!webApp.isFullscreen) {
    try {
      webApp.requestFullscreen?.();
    } catch {
      return;
    }
  }
}

export function toggleTelegramFullscreen(): void {
  const webApp = window.Telegram?.WebApp;
  if (!webApp) return;

  try {
    if (webApp.isFullscreen) {
      webApp.exitFullscreen?.();
    } else {
      webApp.requestFullscreen?.();
    }
  } catch {
    return;
  }
}
