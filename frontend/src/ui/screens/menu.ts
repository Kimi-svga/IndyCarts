/**
 * Главное меню — hero + 12 кнопок + Indy+ баннер + промо зимнего ивента.
 */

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
  { screen: 'profile', icon: 'lucide:user', label: 'Профиль' },
  { screen: 'collection', icon: 'lucide:layers', label: 'Карты' },
  { screen: 'drop', icon: 'lucide:gift', label: 'Дроп' },
  { screen: 'market', icon: 'lucide:trending-up', label: 'Биржа' },
  { screen: 'auction', icon: 'lucide:target', label: 'Аукцион' },
  { screen: 'shop', icon: 'lucide:shopping-cart', label: 'Магазин' },
  { screen: 'pvp', icon: 'lucide:swords', label: 'PvP' },
  { screen: 'bank', icon: 'lucide:landmark', label: 'Банк' },
  { screen: 'clan', icon: 'lucide:shield', label: 'Кланы' },
  { screen: 'rating', icon: 'lucide:trophy', label: 'Рейтинг' },
  { screen: 'ref', icon: 'lucide:users', label: 'Рефералка' },
  { screen: 'plus', icon: 'lucide:gem', label: 'Indy+' },
];

export function renderMenu(
  container: HTMLElement,
  router: Router,
  user: MenuUser | null,
): void {
  // ─── HERO ───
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
    for (const b of badges) {
      badgesWrap.appendChild(renderBadgeIcon(b, 16));
    }
    usernameRow.appendChild(badgesWrap);
  }

  container.appendChild(hero);

  // ─── СЕТКА 3×4 ───
  const grid = document.createElement('div');
  grid.className = 'menu-grid';

  for (const item of ITEMS) {
    const btn = document.createElement('button');
    btn.className = 'menu-item';
    btn.type = 'button';
    btn.innerHTML = `
      <iconify-icon icon="${item.icon}" width="24" height="24"></iconify-icon>
      <div class="menu-label">${item.label}</div>
    `;
    btn.addEventListener('click', () => {
      void router.navigate(item.screen);
    });
    grid.appendChild(btn);
  }

  container.appendChild(grid);

  // ─── INDY+ БАННЕР ───
  const plusBanner = document.createElement('div');
  plusBanner.className = 'menu-plus-banner';
  plusBanner.innerHTML = `
    <div class="menu-plus-icon">
      <iconify-icon icon="lucide:gem" width="24" height="24"></iconify-icon>
    </div>
    <div class="menu-plus-body">
      <div class="menu-plus-title">Indy+</div>
      <div class="menu-plus-sub">+5 попыток в день и бонусы</div>
    </div>
    <iconify-icon icon="lucide:chevron-right" width="18" height="18" style="color: var(--text-mute);"></iconify-icon>
  `;
  plusBanner.addEventListener('click', () => {
    void router.navigate('plus');
  });
  container.appendChild(plusBanner);

  // ─── ЗИМНИЙ ИВЕНТ (промо) ───
  const adventPromo = document.createElement('div');
  adventPromo.className = 'promo-block';
  adventPromo.innerHTML = `
    <div class="promo-icon">
      <iconify-icon icon="lucide:calendar-heart" width="22" height="22"></iconify-icon>
    </div>
    <div class="promo-body">
      <div class="promo-title">Адвент-календарь</div>
      <div class="promo-sub">12–31 декабря · 20 призов</div>
    </div>
    <iconify-icon icon="lucide:chevron-right" width="20" height="20" style="color: var(--text-mute);"></iconify-icon>
  `;
  adventPromo.addEventListener('click', () => {
    void router.navigate('advent');
  });
  container.appendChild(adventPromo);

  const shopPromo = document.createElement('div');
  shopPromo.className = 'promo-block';
  shopPromo.innerHTML = `
    <div class="promo-icon">
      <iconify-icon icon="lucide:snowflake" width="22" height="22"></iconify-icon>
    </div>
    <div class="promo-body">
      <div class="promo-title">Зимний магазин</div>
      <div class="promo-sub">Карты за снежинки</div>
    </div>
    <iconify-icon icon="lucide:chevron-right" width="20" height="20" style="color: var(--text-mute);"></iconify-icon>
  `;
  shopPromo.addEventListener('click', () => {
    void router.navigate('winter-shop');
  });
  container.appendChild(shopPromo);
}

function isBadgeType(value: string): value is BadgeType {
  return value === 'team' || value === 'plus' || value === 'trader' || value === 'admin';
}

function escapeHtml(text: string): string {
  return text.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
}
