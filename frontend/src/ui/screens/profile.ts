import type { Router } from '../router';
import { createTelegramAvatar } from '../components/avatar';
import { clanBadgeIcon } from '../components/clan-badge';

export interface ProfileClan {
  name: string;
  tag: string;
  badge: string | null;
  is_owner: boolean;
  can_display_badge: boolean;
}

interface MeData {
  username: string;
  balance: number;
  snowflakes: number;
  pvp_rating: number;
  daily_streak: number;
  custom_title?: string | null;
  clan?: ProfileClan | null;
}

export function renderProfile(
  container: HTMLElement,
  userData: MeData | null,
  router: Router,
): void {
  const header = document.createElement('div');
  header.className = 'sub-header';

  const back = document.createElement('button');
  back.className = 'back-btn';
  back.type = 'button';
  back.setAttribute('aria-label', 'Назад');
  back.innerHTML = '<iconify-icon icon="lucide:arrow-left" width="18" height="18"></iconify-icon>';
  back.addEventListener('click', () => void router.navigate('menu'));

  const title = document.createElement('div');
  title.className = 'sub-title';
  title.textContent = 'Профиль';

  header.append(back, title);
  if (userData?.username) {
    header.appendChild(createTelegramAvatar(userData.username, 'profile-tg-avatar'));
  }
  container.appendChild(header);

  if (!userData) {
    const empty = document.createElement('div');
    empty.className = 'sub-empty';
    empty.innerHTML = `
      <iconify-icon icon="lucide:user-x" width="48" height="48"></iconify-icon>
      <div class="sub-empty-title">Не авторизован</div>
      <div class="sub-empty-sub">Открой приложение через Telegram</div>
    `;
    container.appendChild(empty);
    return;
  }

  const d = userData;
  const content = document.createElement('div');
  content.className = 'sub-content';

  const card = document.createElement('div');
  card.className = 'sub-card';

  const cardTitle = document.createElement('div');
  cardTitle.className = 'sub-card-title';
  const clanBadge = d.clan?.can_display_badge && d.clan.badge
    ? clanBadgeIcon(d.clan.badge, 24)
    : '';
  cardTitle.innerHTML = `${clanBadge}<span>${escapeHtml(d.custom_title || d.username || 'Expo')}</span>`;
  card.appendChild(cardTitle);

  if (d.clan) {
    card.appendChild(createRow('Клан', `[${d.clan.tag}] ${d.clan.name}`));
  }

  card.append(
    createRow('Баланс', formatNumber(d.balance), 'gold'),
    createRow('Снежинки', String(d.snowflakes)),
    createRow('PvP', String(d.pvp_rating)),
    createRow('Streak', `${d.daily_streak} дней`, 'green'),
  );

  content.appendChild(card);
  container.appendChild(content);
}

function createRow(label: string, value: string, tone = ''): HTMLElement {
  const row = document.createElement('div');
  row.className = 'sub-row';
  row.innerHTML = `
    <span class="sub-row-label">${escapeHtml(label)}</span>
    <span class="sub-row-value ${tone}">${escapeHtml(value)}</span>
  `;
  return row;
}

function formatNumber(value: number): string {
  return value.toLocaleString('ru-RU');
}

function escapeHtml(text: string): string {
  return text.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
}
