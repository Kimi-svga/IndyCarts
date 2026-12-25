import { apiFetch } from '@/api/client';
import { openTelegramLink } from '@/ui/components/links';
import { showToast } from '@/ui/components/toast';

interface PlusInfo {
  is_active: boolean;
  expires_at: string | null;
  days_left: number;
  balance: number;
  price_coins: number;
  price_stars: number;
  duration_days: number;
  annual_price_coins: number;
  annual_price_stars: number;
  annual_duration_days: number;
  annual_discount_percent: number;
  daily_case_available: boolean;
}

interface PlusBenefit {
  icon: string;
  title: string;
  value: string;
  desc: string;
}

interface PlusCardResponse {
  ok: boolean;
  card: { name: string; rarity: string };
}

export async function renderPlus(container: HTMLElement): Promise<void> {
  const title = document.createElement('div');
  title.className = 'info-card-title';
  title.style.padding = '0 4px';
  title.innerHTML = `
    <iconify-icon icon="lucide:gem" width="18" height="18"></iconify-icon>
    INDY+
  `;
  container.appendChild(title);

  const content = document.createElement('div');
  container.appendChild(content);

  const render = async () => {
    content.innerHTML = '<div class="empty-state">Загрузка...</div>';

    let info: PlusInfo;
    let benefits: PlusBenefit[];
    try {
      const [infoData, benefitsData] = await Promise.all([
        apiFetch<PlusInfo>('/api/plus/info'),
        apiFetch<{ benefits: PlusBenefit[] }>('/api/plus/benefits'),
      ]);
      info = infoData;
      benefits = benefitsData.benefits;
    } catch (e) {
      const err = e as { message?: string };
      content.innerHTML = `<div class="empty-state"><div class="empty-text">Ошибка загрузки</div><div class="empty-sub">${escapeHtml(err.message ?? 'Попробуй позже')}</div></div>`;
      return;
    }

    const benefitsHtml = benefits.map((benefit) => `
      <div class="info-row plus-benefit">
        <iconify-icon icon="${escapeAttr(benefit.icon)}" width="20" height="20"></iconify-icon>
        <div class="plus-benefit-body">
          <div class="plus-benefit-title">${escapeHtml(benefit.title)} · <span class="gold">${escapeHtml(benefit.value)}</span></div>
          <div class="plus-benefit-desc">${escapeHtml(benefit.desc)}</div>
        </div>
      </div>
    `).join('');

    content.innerHTML = `
      <div class="info-card plus-status ${info.is_active ? 'active' : ''}">
        <div class="info-row"><span class="info-row-label">Статус</span><span class="info-row-value ${info.is_active ? 'green' : ''}">${info.is_active ? 'Активна' : 'Не активна'}</span></div>
        <div class="info-row"><span class="info-row-label">Срок</span><span class="info-row-value">${info.is_active ? `${formatDate(info.expires_at)} · ${info.days_left} дн.` : '—'}</span></div>
        <div class="info-row"><span class="info-row-label">Месяц</span><span class="info-row-value">${info.duration_days} дн. · ${info.price_stars} ⭐ / ${info.price_coins.toLocaleString('ru-RU')}</span></div>
        <div class="info-row"><span class="info-row-label">Год · −${info.annual_discount_percent}%</span><span class="info-row-value gold">${info.annual_duration_days} дн. · ${info.annual_price_stars} ⭐ / ${info.annual_price_coins.toLocaleString('ru-RU')}</span></div>
        <div class="info-row"><span class="info-row-label">Баланс</span><span class="info-row-value gold">💰 ${info.balance.toLocaleString('ru-RU')}</span></div>
        ${info.is_active ? `<div class="info-row"><span class="info-row-label">Ежедневный кейс</span><span class="info-row-value">${info.daily_case_available ? 'Доступен' : 'Получен сегодня'}</span></div>` : ''}
        <div class="shop-actions">
          <button type="button" class="shop-btn primary" data-action="coins">${info.is_active ? 'Продлить месяц' : 'Купить месяц'} · ${info.price_coins.toLocaleString('ru-RU')}</button>
          <button type="button" class="shop-btn" data-action="coins-annual">${info.is_active ? 'Продлить год' : 'Купить год'} · ${info.annual_price_coins.toLocaleString('ru-RU')} (−${info.annual_discount_percent}%)</button>
          <button type="button" class="shop-btn" data-action="stars">⭐ Месяц/год звёздами — в боте</button>
          ${info.daily_case_available ? '<button type="button" class="shop-btn" data-action="case">🎁 Открыть ежедневный кейс</button>' : ''}
        </div>
      </div>
      <div class="info-card">
        <div class="info-card-title"><iconify-icon icon="lucide:gem" width="18" height="18"></iconify-icon> БОНУСЫ ПОДПИСКИ</div>
        ${benefitsHtml}
      </div>
    `;

    const buyCoins = async (annual: boolean, button: HTMLButtonElement) => {
      button.disabled = true;
      try {
        const result = await apiFetch<{ expires_at: string }>('/api/plus/buy-coins', {
          method: 'POST',
          body: JSON.stringify({ annual }),
        });
        showToast(`Indy+ активна до ${formatDate(result.expires_at)}`, 'success');
        await render();
      } catch (e) {
        const err = e as { message?: string };
        showToast(err.message ?? 'Ошибка покупки', 'error');
        button.disabled = false;
      }
    };

    content.querySelector<HTMLButtonElement>('[data-action="coins"]')?.addEventListener('click', (event) => {
      void buyCoins(false, event.currentTarget as HTMLButtonElement);
    });
    content.querySelector<HTMLButtonElement>('[data-action="coins-annual"]')?.addEventListener('click', (event) => {
      void buyCoins(true, event.currentTarget as HTMLButtonElement);
    });

    content.querySelector('[data-action="stars"]')?.addEventListener('click', () => {
      openTelegramLink('https://t.me/IndyCarts_bot');
    });

    content.querySelector<HTMLButtonElement>('[data-action="case"]')?.addEventListener('click', async (event) => {
      const button = event.currentTarget as HTMLButtonElement;
      button.disabled = true;
      try {
        const result = await apiFetch<PlusCardResponse>('/api/plus/daily-case', { method: 'POST' });
        showToast(`🎁 ${result.card.name} · ${result.card.rarity}`, 'success');
        await render();
      } catch (e) {
        const err = e as { message?: string };
        showToast(err.message ?? 'Ошибка кейса', 'error');
        button.disabled = false;
      }
    });
  };

  await render();
}

function formatDate(value: string | null): string {
  if (!value) return '—';
  const [date] = value.split('T');
  const [year, month, day] = date.split('-');
  return `${day}.${month}.${year}`;
}

function escapeHtml(text: string): string {
  return text.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
}

function escapeAttr(text: string): string {
  return escapeHtml(text).replace(/"/g, '&quot;').replace(/'/g, '&#39;');
}
