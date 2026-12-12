/**
 * Адвент-календарь.
 * API: GET /api/advent/list, POST /api/advent/open
 */

import { apiFetch } from '@/api/client';
import { showToast } from '@/ui/components/toast';

interface AdventDay {
  day: number;
  opened: boolean;
  available: boolean;
  icon: string;
  label: string;
}

interface AdventResponse {
  days: AdventDay[];
  snowflakes: number;
}

export async function renderAdvent(container: HTMLElement): Promise<void> {
  container.innerHTML = '';

  const header = document.createElement('div');
  header.className = 'advent-header';
  header.innerHTML = `
    <div class="advent-title">Адвент</div>
    <div class="advent-snow" id="advent-snow">
      <iconify-icon icon="lucide:snowflake" width="18" height="18"></iconify-icon>
      <span>0</span>
    </div>
  `;
  container.appendChild(header);

  const grid = document.createElement('div');
  grid.className = 'advent-grid';
  grid.innerHTML = '<div class="empty-state">Загрузка...</div>';
  container.appendChild(grid);

  const render = async () => {
    let data: AdventResponse;
    try {
      data = await apiFetch<AdventResponse>('/api/advent/list');
    } catch (e) {
      const err = e as { message?: string };
      grid.innerHTML = `
        <div class="empty-state" style="grid-column: 1 / -1;">
          <iconify-icon icon="lucide:wifi-off" width="48" height="48"></iconify-icon>
          <div class="empty-text">Ошибка загрузки</div>
          <div class="empty-sub">${escapeHtml(err.message ?? 'Попробуй позже')}</div>
        </div>
      `;
      return;
    }

    const snowEl = header.querySelector('#advent-snow span');
    if (snowEl) snowEl.textContent = String(data.snowflakes);

    grid.innerHTML = data.days.map((d) => `
      <button class="advent-day ${d.opened ? 'opened' : ''}"
              data-day="${d.day}"
              ${d.opened || !d.available ? 'disabled' : ''}>
        <div class="advent-day-num">${d.day}</div>
        <div class="advent-day-label">
          <iconify-icon icon="${escapeAttr(d.icon)}" width="12" height="12"></iconify-icon>
          <span>${escapeHtml(d.label)}</span>
        </div>
      </button>
    `).join('');

    grid.querySelectorAll<HTMLButtonElement>('[data-day]:not([disabled])').forEach((btn) => {
      btn.addEventListener('click', () => {
        const day = Number(btn.dataset.day);
        if (day) void openDay(day, render);
      });
    });
  };

  await render();
}

async function openDay(day: number, onDone: () => Promise<void>): Promise<void> {
  try {
    const res = await apiFetch<{ ok: boolean; reward: string; type: string }>(
      '/api/advent/open',
      { method: 'POST', body: JSON.stringify({ day }) },
    );
    showToast(`Приз: ${res.reward}`, 'success');
    await onDone();
  } catch (e) {
    const err = e as { message?: string };
    showToast(err.message ?? 'Ошибка', 'error');
  }
}

function escapeHtml(text: string): string {
  return text.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
}

function escapeAttr(text: string): string {
  return text.replace(/[^a-z0-9:-]/gi, '');
} 
