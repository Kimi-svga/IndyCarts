import { fetchNotifications } from '@/api/notifications';
import type { Notification } from '@/types/notifications';

export async function renderFeed(container: HTMLElement): Promise<void> {
  const data = await fetchNotifications();

  if (data.items.length === 0) {
    const empty = document.createElement('div');
    empty.className = 'sub-empty';
    empty.innerHTML = `
      <iconify-icon icon="lucide:activity" width="48" height="48"></iconify-icon>
      <div class="sub-empty-title">Пока тихо</div>
      <div class="sub-empty-sub">Здесь появятся события и награды</div>
    `;
    container.appendChild(empty);
    return;
  }

  const card = document.createElement('div');
  card.className = 'sub-card';

  const title = document.createElement('div');
  title.className = 'sub-card-title';
  title.textContent = 'Последние события';
  card.appendChild(title);

  for (const item of data.items) {
    card.appendChild(createRow(item));
  }

  container.appendChild(card);
}

function createRow(item: Notification): HTMLElement {
  const row = document.createElement('div');
  row.className = 'sub-row';
  row.innerHTML = `
    <span class="sub-row-label">${escapeHtml(item.title)} · ${escapeHtml(relativeTime(item.created_at))}</span>
    <span class="sub-row-value">${escapeHtml(item.text)}</span>
  `;
  return row;
}

function relativeTime(iso: string): string {
  const diff = Math.floor((Date.now() - new Date(iso).getTime()) / 1000);
  if (diff < 60) return 'только что';
  if (diff < 3600) return `${Math.floor(diff / 60)} мин`;
  if (diff < 86400) return `${Math.floor(diff / 3600)} ч`;
  return `${Math.floor(diff / 86400)} д`;
}

function escapeHtml(text: string): string {
  return text.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
}
