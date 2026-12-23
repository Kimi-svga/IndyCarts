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
  cardsCount?: number;
  collectionValue?: number;
  dailyAttempts?: number;
  dailyStreak?: number;
  snowflakes?: number;
}

export function renderMenu(
  container: HTMLElement,
  router: Router,
  user: MenuUser | null,
): void {
  const hero = document.createElement('div');
  hero.className = 'menu-hero demo-hero';

  const username = user?.username ?? 'Гость';
  const balance = user?.balance ?? 0;
  const badges = (user?.badges ?? []).filter(isBadgeType);
  const attempts = user?.dailyAttempts ?? 0;
  const streak = user?.dailyStreak ?? 0;

  hero.innerHTML = `
    <div class="menu-avatar-slot"></div>
    <div class="menu-hero-info">
      <div class="menu-greeting">${getGreeting()}</div>
      <div class="menu-hero-username-row">
        <div class="menu-hero-username">@${escapeHtml(username)}</div>
      </div>
      <div class="menu-hero-title">${escapeHtml(user?.customTitle ?? 'PLAYER')}</div>
    </div>
    <div class="menu-hero-balance">
      <div class="menu-hero-balance-value">${balance.toLocaleString('ru-RU')}</div>
      <div class="menu-hero-balance-label">Монеты</div>
    </div>
    <div class="menu-hero-sub">${escapeHtml(getSubtitle(attempts, streak))}</div>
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
  container.appendChild(createBentoGrid(getItems(user), router));
}

function getItems(user: MenuUser | null): BentoItem[] {
  const attempts = user?.dailyAttempts ?? 0;
  const cards = user?.cardsCount ?? 0;
  const collectionValue = user?.collectionValue ?? 0;
  const streak = user?.dailyStreak ?? 0;
  const snowflakes = user?.snowflakes ?? 0;

  return [
    {
      screen: 'drop',
      icon: 'lucide:gift',
      label: 'Дроп',
      value: String(attempts),
      description: 'попыток сегодня',
      size: 'hero',
    },
    {
      screen: 'collection',
      icon: 'lucide:layers',
      label: 'Карты',
      value: String(cards),
      description: `${formatNumber(collectionValue)} монет`,
      size: 'wide',
    },
    {
      screen: 'drop-x10',
      icon: 'lucide:layers',
      label: 'Дроп ×10',
      value: '×10',
      description: '10 карт за раз',
      size: 'wide',
    },
    {
      screen: 'pvp',
      icon: 'lucide:swords',
      label: 'PvP',
      value: String(user?.pvpRating ?? 0),
      description: 'рейтинг',
    },
    {
      screen: 'market',
      icon: 'lucide:trending-up',
      label: 'Биржа',
      description: 'Купля и продажа',
    },
    {
      screen: 'auction',
      icon: 'lucide:target',
      label: 'Аукцион',
      description: 'Ставки и выкуп',
      size: 'wide',
    },
    {
      screen: 'shop',
      icon: 'lucide:shopping-cart',
      label: 'Магазин',
      description: 'Карты и попытки',
      size: 'tall',
    },
    {
      screen: 'bank',
      icon: 'lucide:landmark',
      label: 'Банк',
      description: 'Кредиты и доверие',
    },
    {
      screen: 'clan',
      icon: 'lucide:shield',
      label: 'Кланы',
      description: 'Constructor’s Cup',
      size: 'wide',
    },
    {
      screen: 'profile',
      icon: 'lucide:activity',
      label: 'Сегодня',
      value: `${streak} дн.`,
      description: `${snowflakes} снежинок`,
      size: 'full',
    },
    {
      screen: 'more',
      icon: 'lucide:layout-grid',
      label: 'Ещё',
      description: 'Рейтинг, рефералка и Indy+',
      size: 'wide',
    },
  ];
}

function getGreeting(): string {
  const hour = new Date().getHours();
  if (hour >= 5 && hour < 12) return 'ДОБРОЕ УТРО';
  if (hour >= 12 && hour < 18) return 'ДОБРЫЙ ДЕНЬ';
  if (hour >= 18 && hour < 23) return 'ДОБРЫЙ ВЕЧЕР';
  return 'ДОБРОЙ НОЧИ';
}

function getSubtitle(attempts: number, streak: number): string {
  if (attempts > 0) return `${attempts} попыток ждут · ${streak} дн. стрик`;
  return 'Попытки закончились · загляни в магазин';
}

function formatNumber(value: number): string {
  return value.toLocaleString('ru-RU');
}

function isBadgeType(value: string): value is BadgeType {
  return value === 'team' || value === 'plus' || value === 'trader' || value === 'admin';
}

function escapeHtml(text: string): string {
  return text.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
}
