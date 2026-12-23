/**
 * Header — логотип + поиск + уведомления + шестерёнка + терминал.
 * + зимой: снежинка у логотипа, леденец-пасхалка справа.
 */

import type { Router } from '../router';
import { SettingsModal } from '@/settings/modal';
import { openNotificationsSheet } from './notifications';
import { openSearchModal } from './search';
import { apiFetch } from '@/api/client';
import { showToast } from './toast';

export function createHeader(router: Router): HTMLElement {
  const header = document.createElement('div');
  header.className = 'app-header';

  header.innerHTML = `
    <div class="hdr-brand" data-action="home" role="button" tabindex="0" aria-label="На главную">
      <svg class="hdr-mark" viewBox="0 0 48 48" fill="none" stroke="currentColor" stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
        <path d="M8 10 L24 40 L40 10" />
        <path d="M8 10 L8 24 L24 14 L40 24 L40 10" />
      </svg>
      <div class="hdr-word">VISUAL <span>MERGE</span></div>
      <iconify-icon class="winter-flake" icon="lucide:snowflake" width="16" height="16"></iconify-icon>
    </div>
    <div class="hdr-actions">
      <button class="app-header-btn hdr-btn" data-action="search" title="Поиск игрока">
        <iconify-icon icon="lucide:search" width="15" height="15"></iconify-icon>
      </button>
      <button class="app-header-btn hdr-btn notif-btn" data-action="notifications" title="Уведомления">
        <iconify-icon icon="lucide:bell" width="15" height="15"></iconify-icon>
        <span class="notif-dot hidden" id="notif-dot">0</span>
      </button>
      <button class="app-header-btn hdr-btn" data-action="more" title="Ещё">
        <iconify-icon icon="lucide:layout-grid" width="15" height="15"></iconify-icon>
      </button>
      <button class="app-header-btn hdr-btn" data-action="settings" title="Настройки">
        <iconify-icon icon="lucide:settings" width="15" height="15"></iconify-icon>
      </button>
      <button class="app-header-btn hdr-btn" data-action="terminal" title="Admin">
        <iconify-icon icon="lucide:terminal" width="15" height="15"></iconify-icon>
      </button>
      <button class="candy-btn hdr-candy" data-action="candy" type="button" title="?">
        <svg viewBox="0 0 32 32" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
          <defs>
            <pattern id="vmCaneStripes" x="0" y="0" width="8" height="8" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
              <rect width="8" height="8" fill="#ffffff"/>
              <rect width="4" height="8" fill="#e63946"/>
            </pattern>
          </defs>
          <path d="M 10 28 L 10 14 Q 10 6 18 6 Q 24 6 24 12 L 24 18"
                fill="none" stroke="url(#vmCaneStripes)" stroke-width="6" stroke-linecap="round"/>
          <path d="M 11 28 L 11 15 Q 11 9 17 9 Q 21 9 21 13"
                fill="none" stroke="rgba(255,255,255,0.5)" stroke-width="2" stroke-linecap="round"/>
        </svg>
      </button>
    </div>
  `;

  const modal = new SettingsModal();

  header.querySelector('[data-action="home"]')?.addEventListener('click', () => {
    void router.navigate('menu');
  });

  header.querySelector('[data-action="more"]')?.addEventListener('click', () => {
    void router.navigate('more');
  });

  header
    .querySelector('[data-action="search"]')
    ?.addEventListener('click', () => {
      openSearchModal((username) => {
        const openPlayer = (window as unknown as {
          __vm_open_player?: (u: string) => void;
        }).__vm_open_player;
        if (openPlayer) openPlayer(username);
      });
    });

  header
    .querySelector('[data-action="notifications"]')
    ?.addEventListener('click', () => {
      void openNotificationsSheet();
    });

  header
    .querySelector('[data-action="settings"]')
    ?.addEventListener('click', () => {
      modal.open();
    });

  header
    .querySelector('[data-action="terminal"]')
    ?.addEventListener('click', () => {
      void router.navigate('terminal');
    });

  // ═══ ПАСХАЛКА (леденец) ═══
  const candyBtn = header.querySelector('[data-action="candy"]');
  candyBtn?.addEventListener('click', () => {
    void triggerEasterEgg(candyBtn as HTMLElement);
  });

  return header;
}

// ═══ Пасхалка: API + анимация ═══

let eggCooldown = false;

async function triggerEasterEgg(btn: HTMLElement): Promise<void> {
  if (eggCooldown) return;
  eggCooldown = true;

  try {
    if (navigator.vibrate) navigator.vibrate([20, 30, 20]);
  } catch {
    // ignore
  }

  const burst = createBurst(btn);

  try {
    const res = await apiFetch<{ ok: boolean; reward: number; snowflakes: number }>(
      '/api/winter/easter-egg',
      { method: 'POST' },
    );
    showEggToast(burst, `+${res.reward} снежинок!`);
    showToast(`+${res.reward} снежинок!`, 'success');
  } catch (e) {
    const err = e as { message?: string; status?: number };
    if (err.status === 400) {
      showEggToast(burst, 'Ты уже нашёл секрет');
    } else {
      showEggToast(burst, err.message ?? 'Ошибка');
    }
  }

  window.setTimeout(() => { eggCooldown = false; }, 5000);
}

function createBurst(btn: HTMLElement): HTMLElement {
  const burst = document.createElement('div');
  burst.className = 'egg-burst visible';
  document.body.appendChild(burst);

  const rect = btn.getBoundingClientRect();
  const cx = rect.left + rect.width / 2;
  const cy = rect.top + rect.height / 2;

  const symbols = ['snowflake', 'star', 'sparkles'];
  for (let i = 0; i < 24; i++) {
    const p = document.createElement('div');
    p.className = 'egg-particle';
    const angle = (Math.PI * 2 * i) / 24 + Math.random() * 0.3;
    const dist = 80 + Math.random() * 120;
    p.style.left = cx + 'px';
    p.style.top = cy + 'px';
    p.style.setProperty('--dx', Math.cos(angle) * dist + 'px');
    p.style.setProperty('--dy', Math.sin(angle) * dist + 'px');
    p.style.animationDelay = (Math.random() * 0.15) + 's';
    p.innerHTML = `<iconify-icon icon="lucide:${symbols[i % symbols.length]}" width="16" height="16" style="color:${i % 2 ? '#e63946' : '#b4dcff'};"></iconify-icon>`;
    burst.appendChild(p);
  }

  window.setTimeout(() => burst.remove(), 1600);
  return burst;
}

function showEggToast(_burst: HTMLElement, text: string): void {
  const toast = document.createElement('div');
  toast.className = 'egg-toast';
  toast.innerHTML = `<iconify-icon icon="lucide:snowflake" width="16" height="16"></iconify-icon><span>${text}</span>`;
  document.body.appendChild(toast);

  requestAnimationFrame(() => toast.classList.add('visible'));

  window.setTimeout(() => {
    toast.classList.remove('visible');
    window.setTimeout(() => toast.remove(), 400);
  }, 2500);
}
