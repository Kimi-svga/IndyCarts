import type { Router } from '../router';
import { renderBadgeIcon, type BadgeType } from '../components/badges';
import { createTelegramAvatar } from '../components/avatar';
import { createBentoGrid, type BentoItem } from '../components/bento';

export interface MenuUser {
  username: string;
  balance: number;
  pvpRating: number;
  badges?: string[];
  customTitle?: string | null;
  plusTier?: string;
}

const ITEMS: BentoItem[] = [
  { screen: 'collection', icon: 'lucide:layers', label: 'Карты', description: 'Коллекция и прогресс', size: 'wide' },
  { screen: 'drop', icon: 'lucide:gift', label: 'Дроп', description: 'Новые карты каждый день', size: 'tall' },
  { screen: 'pvp', icon: 'lucide:swords', label: 'PvP', description: 'PvP и рейтинг' },
  { screen: 'market', icon: 'lucide:trending-up', label: 'Биржа', description: 'Купля и продажа' },
  { screen: 'auction', icon: 'lucide:target', label: 'Аукцион', description: 'Ставки и выкуп', size: 'wide' },
  { screen: 'shop', icon: 'lucide:shopping-cart', label: 'Магазин', description: 'Карты и попытки' },
  { screen: 'bank', icon: 'lucide:landmark', label: 'Банк', description: 'Кредиты и доверие' },
  { screen: 'clan', icon: 'lucide:shield', label: 'Кланы', description: 'Constructor’s Cup', size: 'wide' },
  { screen: 'more', icon: 'lucide:layout-grid', label: 'Ещё', description: 'Рейтинг, рефералка и Indy+', size: 'wide' },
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
  const badges = (user?.badges ?? []).filter(isBadgeType);

  hero.innerHTML = `
    <div class="menu-avatar-slot"></div>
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

  hero.querySelector('.menu-avatar-slot')?.replaceWith(
    createTelegramAvatar(username, 'menu-avatar'),
  );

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
  container.appendChild(createBentoGrid(ITEMS, router));
}

function isBadgeType(value: string): value is BadgeType {
  return value === 'team' || value === 'plus' || value === 'trader' || value === 'admin';
}

function escapeHtml(text: string): string {
  return text.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
}
