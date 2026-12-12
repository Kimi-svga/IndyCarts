/**
 * Зимний магазин — покупка карт за снежинки.
 * API: GET /api/winter-shop/list, POST /api/winter-shop/buy
 */

import { apiFetch } from '@/api/client';
import { showToast } from '@/ui/components/toast';

interface ShopItem {
  id: number;
  name: string;
  description: string | null;
  price: number;
  icon: string;
  image_url: string | null;
}

interface ShopResponse {
  items: ShopItem[];
  snowflakes: number;
}

export async function renderWinterShop(container: HTMLElement): Promise<void> {
  container.innerHTML = '';

  const header = document.createElement('div');
  header.className = 'advent-header';
  header.innerHTML = `
    <div class="advent-title">Зимний магазин</div>
    <div class="advent-snow" id="shop-snow">
      <iconify-icon icon="lucide:snowflake" width="18" height="18"></iconify-icon>
      <span>0</span>
    </div>
  `;
  container.appendChild(header);

  const list = document.createElement('div');
  list.className = 'shop-list';
  list.innerHTML = '<div class="empty-state">Загрузка...</div>';
  container.appendChild(list);

  const render = async () => {
    let data: ShopResponse;
    try {
      data = await apiFetch<ShopResponse>('/api/winter-shop/list');
    } catch (e) {
      const err = e as { message?: string };
      list.innerHTML = `
        <div class="empty-state">
          <iconify-icon icon="lucide:wifi-off" width="48" height="48"></iconify-icon>
          <div class="empty-text">Ошибка загрузки</div>
          <div class="empty-sub">${escapeHtml(err.message ?? 'Попробуй позже')}</div>
        </div>
      `;
      return;
    }

    const snowEl = header.querySelector('#shop-snow span');
    if (snowEl) snowEl.textContent = String(data.snowflakes);

    if (data.items.length === 0) {
      list.innerHTML = `
        <div class="empty-state">
          <iconify-icon icon="lucide:snowflake" width="48" height="48"></iconify-icon>
          <div class="empty-text">Магазин пуст</div>
          <div class="empty-sub">Загляни позже</div>
        </div>
      `;
      return;
    }

    list.innerHTML = data.items.map((item) => `
      <div class="shop-item">
        <div class="shop-item-img">
          ${item.image_url
            ? `<img src="${escapeAttr(item.image_url)}" alt="${escapeHtml(item.name)}" loading="lazy" style="width:100%;height:100%;object-fit:contain;" />`
            : `<iconify-icon icon="${escapeAttr(item.icon)}" width="32" height="32"></iconify-icon>`}
        </div>
        <div class="shop-item-body">
          <div class="shop-item-name">${escapeHtml(item.name)}</div>
          ${item.description ? `<div class="shop-item-desc">${escapeHtml(item.description)}</div>` : ''}
          <div class="shop-item-price">
            <iconify-icon icon="lucide:snowflake" width="12" height="12"></iconify-icon>
            ${item.price}
          </div>
        </div>
        <button class="shop-item-btn" data-buy="${item.id}">Купить</button>
      </div>
    `).join('');

    list.querySelectorAll<HTMLButtonElement>('[data-buy]').forEach((btn) => {
      btn.addEventListener('click', () => {
        const id = Number(btn.dataset.buy);
        if (id) void buyItem(id, btn, render);
      });
    });
  };

  await render();
}

async function buyItem(id: number, btn: HTMLButtonElement, onDone: () => Promise<void>): Promise<void> {
  if (btn.disabled) return;
  btn.disabled = true;
  btn.textContent = '...';

  try {
    const res = await apiFetch<{ ok: boolean; name: string; snowflakes: number }>(
      '/api/winter-shop/buy',
      { method: 'POST', body: JSON.stringify({ item_id: id }) },
    );
    showToast(`Куплено: ${res.name}`, 'success');
    await onDone();
  } catch (e) {
    const err = e as { message?: string };
    showToast(err.message ?? 'Ошибка', 'error');
    btn.disabled = false;
    btn.textContent = 'Купить';
  }
}

function escapeHtml(text: string): string {
  return text.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
}

function escapeAttr(text: string): string {
  return text.replace(/[^a-z0-9:/._-]/gi, '');
  } 
