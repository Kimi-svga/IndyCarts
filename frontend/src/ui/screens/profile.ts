import { createTelegramAvatar } from '../components/avatar';

interface MeData {
  telegram_id: number;
  username: string;
  balance: number;
  cards_count: number;
  collection_value: number;
  pvp_rating: number;
  pvp_wins: number;
  pvp_losses: number;
  daily_streak: number;
  trust_score: number;
  daily_attempts: number;
  plus_tier: string;
  plus_expires_at: string | null;
  ban_level: string;
  custom_title?: string | null;
}

interface ProfileTile {
  icon: string;
  label: string;
  value: string;
  size?: 'normal' | 'wide' | 'tall';
  tone?: string;
}

interface ProfileRow {
  icon: string;
  label: string;
  value: string;
  tone?: string;
}

export function renderProfile(
  container: HTMLElement,
  userData: MeData | null,
): void {
  if (!userData) {
    container.innerHTML = `
      <div class="empty-state">
        <iconify-icon icon="lucide:user-x" width="48" height="48"></iconify-icon>
        <div class="empty-text">Не авторизован</div>
        <div class="empty-sub">Открой приложение через Telegram</div>
      </div>
    `;
    return;
  }

  const d = userData;
  const plusActive = d.plus_tier === 'indy_plus'
    && (!d.plus_expires_at || Date.parse(d.plus_expires_at) > Date.now());

  const header = document.createElement('section');
  header.className = 'messenger-profile';
  header.appendChild(createTelegramAvatar(d.username, 'profile-avatar'));

  const identity = document.createElement('div');
  identity.className = 'messenger-profile-identity';

  const name = document.createElement('div');
  name.className = 'messenger-profile-name';
  name.textContent = d.username ? `@${d.username}` : 'Telegram игрок';

  const title = document.createElement('div');
  title.className = 'messenger-profile-title';
  title.textContent = d.custom_title || 'Игрок Indy Carts';

  const meta = document.createElement('div');
  meta.className = 'messenger-profile-meta';
  meta.textContent = `Telegram ID: ${d.telegram_id}`;

  identity.append(name, title, meta);
  header.appendChild(identity);

  if (d.username) {
    const telegramLink = document.createElement('a');
    telegramLink.className = 'messenger-profile-link';
    telegramLink.href = `https://t.me/${encodeURIComponent(d.username)}`;
    telegramLink.target = '_blank';
    telegramLink.rel = 'noopener noreferrer';
    telegramLink.title = 'Открыть в Telegram';
    telegramLink.setAttribute('aria-label', 'Открыть профиль в Telegram');
    telegramLink.innerHTML = '<iconify-icon icon="lucide:send" width="19" height="19"></iconify-icon>';
    telegramLink.addEventListener('click', (event) => {
      const telegram = window.Telegram?.WebApp;
      if (!telegram) return;
      event.preventDefault();
      telegram.openTelegramLink(telegramLink.href);
    });
    header.appendChild(telegramLink);
  }

  container.appendChild(header);
  container.appendChild(createProfileBento(d, plusActive));
  container.appendChild(createProfileList(d, plusActive));
}

function createProfileBento(d: MeData, plusActive: boolean): HTMLElement {
  const grid = document.createElement('div');
  grid.className = 'bento-grid profile-bento';

  const tiles: ProfileTile[] = [
    { icon: 'lucide:coins', label: 'Баланс', value: formatNumber(d.balance), size: 'wide', tone: 'gold' },
    { icon: 'lucide:layers', label: 'Карт', value: String(d.cards_count) },
    { icon: 'lucide:trophy', label: 'Коллекция', value: formatNumber(d.collection_value) },
    { icon: 'lucide:swords', label: 'PvP рейтинг', value: String(d.pvp_rating), size: 'tall', tone: 'blue' },
    { icon: 'lucide:flame', label: 'Стрик', value: `${d.daily_streak} дн.`, tone: 'yellow' },
    { icon: 'lucide:zap', label: 'Попытки', value: String(d.daily_attempts) },
    { icon: 'lucide:gem', label: 'Indy+', value: plusActive ? 'Активен' : 'Не активен', size: 'wide', tone: plusActive ? 'gold' : '' },
  ];

  for (const tile of tiles) {
    grid.appendChild(createProfileTile(tile));
  }

  return grid;
}

function createProfileTile(tile: ProfileTile): HTMLElement {
  const element = document.createElement('div');
  element.className = `profile-tile bento-${tile.size ?? 'normal'}`;
  element.innerHTML = `
    <iconify-icon icon="${tile.icon}" width="22" height="22"></iconify-icon>
    <div class="profile-tile-body">
      <div class="profile-tile-label">${escapeHtml(tile.label)}</div>
      <div class="profile-tile-value ${tile.tone ?? ''}">${escapeHtml(tile.value)}</div>
    </div>
  `;
  return element;
}

function createProfileList(d: MeData, plusActive: boolean): HTMLElement {
  const list = document.createElement('div');
  list.className = 'messenger-list';

  const rows: ProfileRow[] = [
    { icon: 'lucide:at-sign', label: 'Username', value: d.username ? `@${d.username}` : '—' },
    { icon: 'lucide:hash', label: 'Telegram ID', value: String(d.telegram_id) },
    { icon: 'lucide:swords', label: 'PvP W/L', value: `${d.pvp_wins} / ${d.pvp_losses}` },
    { icon: 'lucide:shield-check', label: 'Trust', value: String(d.trust_score) },
    { icon: 'lucide:gem', label: 'Indy+', value: plusActive ? 'Активен' : 'Не активен', tone: plusActive ? 'gold' : '' },
    {
      icon: 'lucide:ban',
      label: 'Статус',
      value: d.ban_level === 'none' ? 'Свободен' : d.ban_level,
      tone: d.ban_level === 'none' ? 'green' : 'red',
    },
  ];

  for (const row of rows) {
    const item = document.createElement('div');
    item.className = 'messenger-list-item';
    item.innerHTML = `
      <div class="messenger-list-icon">
        <iconify-icon icon="${row.icon}" width="18" height="18"></iconify-icon>
      </div>
      <div class="messenger-list-copy">
        <div class="messenger-list-label">${escapeHtml(row.label)}</div>
        <div class="messenger-list-value ${row.tone ?? ''}">${escapeHtml(row.value)}</div>
      </div>
    `;
    list.appendChild(item);
  }

  return list;
}

function formatNumber(value: number): string {
  return value.toLocaleString('ru-RU');
}

function escapeHtml(text: string): string {
  return text
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#039;');
}
