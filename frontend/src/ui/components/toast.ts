/**
 * Единый тост для новых экранов.
 */

export function showToast(
  text: string,
  type: 'success' | 'error' | 'info' | 'cursed' = 'info',
): void {
  const el = document.createElement('div');
  el.className = `toast toast-${type}`;
  el.textContent = text;
  document.body.appendChild(el);

  requestAnimationFrame(() => el.classList.add('visible'));
  window.setTimeout(() => {
    el.classList.remove('visible');
    window.setTimeout(() => el.remove(), 300);
  }, 3000);
}
