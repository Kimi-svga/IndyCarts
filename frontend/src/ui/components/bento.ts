import type { Router, ScreenName } from '../router';

export type BentoSize = 'normal' | 'wide' | 'tall' | 'hero' | 'full';

export interface BentoItem {
  screen: ScreenName;
  icon: string;
  label: string;
  description?: string;
  value?: string;
  size?: BentoSize;
}

export function createBentoGrid(items: BentoItem[], router: Router): HTMLElement {
  const grid = document.createElement('div');
  grid.className = 'menu-grid bento-grid';

  for (const item of items) {
    const button = document.createElement('button');
    button.className = `menu-item bento-item bento-${item.size ?? 'normal'}`;
    button.type = 'button';
    button.innerHTML = `
      <iconify-icon class="bento-icon" icon="${item.icon}" width="24" height="24"></iconify-icon>
      <div class="bento-body">
        <div class="menu-label bento-label">${escapeHtml(item.label)}</div>
        ${item.value !== undefined ? `<div class="bento-value">${escapeHtml(item.value)}</div>` : ''}
        ${item.description ? `<div class="bento-description">${escapeHtml(item.description)}</div>` : ''}
      </div>
    `;
    button.addEventListener('click', () => void router.navigate(item.screen));
    grid.appendChild(button);
  }

  return grid;
}

function escapeHtml(text: string): string {
  return text
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#039;');
}
