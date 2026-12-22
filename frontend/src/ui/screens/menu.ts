import type { Router, ScreenName } from '../router';
import { renderBadgeIcon, type BadgeType } from '../components/badges';

export interface MenuUser {
  username: string;
  balance: number;
  pvpRating: number;
  badges?: string[];
  customTitle?: string | null;
  plusTier?: string;
}

interface MenuItem {
  screen: ScreenName;
  icon: string;
  label: string;
}

const ITEMS: MenuItem[] = [
  { screen: 'collection', icon: 'lucide:layers', label: 'Карты' },
  { screen: 'drop', icon: 'lucide:gift', label: 'Дроп' },
  { screen: 'pvp', icon: 'lucide:swords', label: 'PvP' },
  { screen: 'market', icon: 'lucide:trending-up', label: 'Биржа' },
  { screen: 'auction', icon: 'lucide:target', label: 'Аукцион' },
  { screen: 'shop', icon: 'lucide:shopping-cart', label: 'Магазин' },
  { screen: 'bank', icon: 'lucide:landmark', label: 'Банк' },
  { screen: 'clan', icon: 'lucide:shield', label: 'Кланы' },
  { screen: 'more', icon: 'lucide:layout-grid', label: 'Ещё' },
];

export function renderMenu(
  container: HTMLElement,
  router: Router,
  user: MenuUser | null,
): void {
  const hero = document.createElement('div');
  hero.className = 'menu-hero';

  const username = user?.username ?? 'Гость';
  const balance = user?.balance ?? 0;
  const firstLetter = username[0]?.toUpperCase() ?? '?';
  const badges = (user?.badges ?? []).filter(isBadgeType);

  hero.innerHTML = `
    <div class="menu-avatar">${escapeHtml(firstLetter)}</div>
    <div class="menu-hero-info">
      <div class="menu-hero-username-row">
        <div class="menu-hero-username">@${escapeHtml(username)}</div>
      </div>
      <div class="menu-hero-title">${escapeHtml(user?.customTitle ?? 'PLAYER')}</div>
    </div>
    <div class="menu-hero-balance">
      <div class="menu-hero-balance-value">${balance.toLocaleString('ru-RU')}</div>
      <div class="menu-hero-balance-label">Монеты</div>
    </div>
  `;

  const usernameRow = hero.querySelector('.menu-hero-username-row');
  if (usernameRow && badges.length > 0) {
    const badgesWrap = document.createElement('div');
    badgesWrap.className = 'menu-hero-badges';
    for (const badge of badges) {
      badgesWrap.appendChild(renderBadgeIcon(badge, 16));
    }
    usernameRow.appendChild(badgesWrap);
  }

  container.appendChild(hero);

  const grid = document.createElement('div');
  grid.className = 'menu-grid';
  for (const item of ITEMS) {
    const button = document.createElement('button');
    button.className = 'menu-item';
    button.type = 'button';
    button.innerHTML = `
      <iconify-icon icon="${item.icon}" width="24" height="24"></iconify-icon>
      <div class="menu-label">${item.label}</div>
    `;
    button.addEventListener('click', () => void router.navigate(item.screen));
    grid.appendChild(button);
  }
  container.appendChild(grid);
}

function isBadgeType(value: string): value is BadgeType {
  return value === 'team' || value === 'plus' || value === 'trader' || value === 'admin';
}

function escapeHtml(text: string): string {
  return text.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
}
