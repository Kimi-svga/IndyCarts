export function openTelegramLink(url: string): void {
  const webApp = window.Telegram?.WebApp;
  if (webApp) {
    webApp.openTelegramLink(url);
    return;
  }
  window.open(url, '_blank', 'noopener');
}

export async function copyText(text: string): Promise<boolean> {
  try {
    await navigator.clipboard.writeText(text);
    return true;
  } catch {
    return false;
  }
}
