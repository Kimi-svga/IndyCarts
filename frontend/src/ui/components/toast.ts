/**
 * Единый тост для новых экранов.
 */

const MAX_TOASTS = 3;

export function ensureToastContainer(): HTMLElement {
  const existing = document.getElementById('toast-container');
  if (existing) {
    return existing;
  }

  const element = document.createElement('div');
  element.id = 'toast-container';
  document.body.appendChild(element);
  return element;
}

export function showToast(
  text: string,
  type: 'success' | 'error' | 'info' | 'cursed' = 'info',
): void {
  const host = ensureToastContainer();
  while (host.children.length >= MAX_TOASTS) {
    host.firstElementChild?.remove();
  }

  const element = document.createElement('div');
  element.className = `toast toast-${type}`;
  element.setAttribute('role', type === 'error' ? 'alert' : 'status');

  const textElement = document.createElement('span');
  element.appendChild(textElement);

  let timer: number | null = null;
  const dismiss = () => {
    if (timer !== null) window.clearTimeout(timer);
    element.classList.remove('visible');
    window.setTimeout(() => element.remove(), 180);
  };

  if (type === 'error') {
    const close = document.createElement('button');
    close.type = 'button';
    close.className = 'toast-close';
    close.setAttribute('aria-label', 'Закрыть уведомление');
    close.innerHTML = '<iconify-icon icon="lucide:x" width="14" height="14" aria-hidden="true"></iconify-icon>';
    close.addEventListener('click', dismiss);
    element.appendChild(close);
  }

  host.appendChild(element);
  requestAnimationFrame(() => {
    textElement.textContent = text;
    element.classList.add('visible');
  });

  if (type !== 'error') {
    timer = window.setTimeout(dismiss, 3000);
  }
}
