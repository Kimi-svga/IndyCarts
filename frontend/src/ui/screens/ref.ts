import { apiFetch } from '@/api/client';
import { copyText, openTelegramLink } from '@/ui/components/links';
import { showToast } from '@/ui/components/toast';

interface RefResponse {
  link: string;
  referrals_count: number;
  bonus_money: number;
  bonus_attempts: number;
  top: Array<{ username: string; count: number }>;
}

export async function renderRef(container: HTMLElement): Promise<void> {
  const title = document.createElement('div');
  title.className = 'info-card-title';
  title.style.padding = '0 4px';
  title.innerHTML = `
    <iconify-icon icon="lucide:users" width="18" height="18"></iconify-icon>
    Рефералы
  `;
  container.appendChild(title);

  const content = document.createElement('div');
  content.innerHTML = '<div class="empty-state">Загрузка...</div>';
  container.appendChild(content);

  let data: RefResponse;
  try {
    data = await apiFetch<RefResponse>('/api/ref');
  } catch (e) {
    const err = e as { message?: string };
    content.innerHTML = `<div class="empty-state"><div class="empty-text">Ошибка загрузки</div><div class="empty-sub">${escapeHtml(err.message ?? 'Попробуй позже')}</div></div>`;
    return;
  }

  const shareUrl = `https://t.me/share/url?url=${encodeURIComponent(data.link)}&text=${encodeURIComponent('Играй в Indy Carts!')}`;
  const top = data.top.length > 0
    ? data.top.map((user, index) => `
        <div class="info-row">
          <span class="info-row-label">${index + 1}. @${escapeHtml(user.username)}</span>
          <span class="info-row-value">${user.count}</span>
        </div>
      `).join('')
    : '<div class="empty-sub">Пока никто не присоединился</div>';

  content.innerHTML = `
    <div class="info-card">
      <div class="info-row"><span class="info-row-label">Приглашено</span><span class="info-row-value green">${data.referrals_count}</span></div>
      <div class="info-row"><span class="info-row-label">Награда за друга</span><span class="info-row-value gold">${data.bonus_money.toLocaleString('ru-RU')} монет, ${data.bonus_attempts} попыток</span></div>
      <div class="ref-link">${escapeHtml(data.link)}</div>
      <div class="shop-actions">
        <button type="button" class="shop-btn primary" data-action="copy">Копировать ссылку</button>
        <button type="button" class="shop-btn" data-action="share">Поделиться</button>
      </div>
    </div>
    <div class="info-card">
      <div class="info-card-title"><iconify-icon icon="lucide:trophy" width="18" height="18"></iconify-icon> Топ рефереров</div>
      ${top}
    </div>
  `;

  content.querySelector('[data-action="copy"]')?.addEventListener('click', async () => {
    const copied = await copyText(data.link);
    showToast(copied ? 'Ссылка скопирована' : 'Не удалось скопировать', copied ? 'success' : 'error');
  });
  content.querySelector('[data-action="share"]')?.addEventListener('click', () => {
    openTelegramLink(shareUrl);
  });
}

function escapeHtml(text: string): string {
  return text.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
}
