import type { Router, ScreenName } from '../router';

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
  const attempts = user?.dailyAttempts ?? 0;
  const streak = user?.dailyStreak ?? 0;
  const snowflakes = user?.snowflakes ?? 0;
  const displayName = user?.username || 'Expo';
  const adventDay = new Date().getMonth() === 11 ? new Date().getDate() : '—';

  container.innerHTML = `
    <div class="hero">
      <div class="hero-time">${getGreeting()}</div>
      <div class="hero-name">${escapeHtml(displayName)}<span>.</span></div>
      <div class="hero-sub">Ты в игре <b>${streak} дн. подряд</b>. ${attempts > 0 ? 'Продолжай.' : 'Попытки закончились.'}</div>
    </div>

    <div class="bento">
      <button class="tile t-2x2 tile-drop" data-screen="drop">
        <div class="td-top">
          <div class="td-label">Дроп</div>
          <iconify-icon icon="lucide:gift" class="td-icon" width="20" height="20"></iconify-icon>
        </div>
        <div>
          <div class="td-main">${attempts}<small>/10</small></div>
          <div class="td-sub">попыток осталось</div>
        </div>
      </button>

      <button class="tile t-2x1 tile-balance" data-screen="profile">
        <div class="tb-label">Баланс</div>
        <div class="tb-main">${formatNumber(user?.balance ?? 0)}<small>монет</small></div>
      </button>

      <button class="tile t-1x1 tile-std" data-screen="collection">
        <iconify-icon icon="lucide:layers" class="ts-icon" width="18" height="18"></iconify-icon>
        <div class="ts-label">Карты</div>
      </button>

      <button class="tile t-1x1 tile-std" data-screen="market">
        <iconify-icon icon="lucide:trending-up" class="ts-icon" width="18" height="18"></iconify-icon>
        <div class="ts-label">Биржа</div>
      </button>

      <button class="tile t-1x1 tile-std" data-screen="auction">
        <iconify-icon icon="lucide:target" class="ts-icon" width="18" height="18"></iconify-icon>
        <div class="ts-label">Аукцион</div>
      </button>

      <button class="tile t-1x1 tile-std" data-screen="pvp">
        <iconify-icon icon="lucide:swords" class="ts-icon" width="18" height="18"></iconify-icon>
        <div class="ts-label">PvP</div>
      </button>

      <button class="tile t-1x1 tile-std" data-screen="bank">
        <iconify-icon icon="lucide:landmark" class="ts-icon" width="18" height="18"></iconify-icon>
        <div class="ts-label">Банк</div>
      </button>

      <button class="tile t-1x1 tile-std" data-screen="clan">
        <iconify-icon icon="lucide:shield" class="ts-icon" width="18" height="18"></iconify-icon>
        <div class="ts-label">Кланы</div>
      </button>

      <button class="tile t-1x1 tile-std" data-screen="rating">
        <iconify-icon icon="lucide:trophy" class="ts-icon" width="18" height="18"></iconify-icon>
        <div class="ts-label">Рейтинг</div>
      </button>

      <button class="tile t-1x2 tile-tall" data-screen="shop">
        <iconify-icon icon="lucide:shopping-bag" class="tt-icon" width="20" height="20"></iconify-icon>
        <div>
          <div class="tt-label">Магазин</div>
          <div class="tt-value">→</div>
        </div>
      </button>

      <button class="tile t-1x2 tile-tall" data-screen="advent">
        <iconify-icon icon="lucide:calendar-heart" class="tt-icon" width="20" height="20"></iconify-icon>
        <div>
          <div class="tt-label">Адвент</div>
          <div class="tt-value">${adventDay}</div>
        </div>
      </button>

      <button class="tile t-4x1 tile-feed" data-screen="feed">
        <span class="tf-dot"></span>
        <div class="tf-text"><b>Сегодня</b> · ${streak} дн. стрик · ${snowflakes} снежинок</div>
        <div class="tf-time">сегодня</div>
      </button>
    </div>

    <div class="design-credit">
      <span class="credit-line"></span>
      <span class="credit-text">Design by <b>Expo</b></span>
      <span class="credit-line"></span>
    </div>
  `;

  container.querySelectorAll<HTMLButtonElement>('[data-screen]').forEach((button) => {
    button.addEventListener('click', () => {
      const screen = button.dataset.screen as ScreenName | undefined;
      if (screen) void router.navigate(screen);
    });
  });
}

function getGreeting(): string {
  const hour = new Date().getHours();
  if (hour >= 5 && hour < 12) return 'ДОБРОЕ УТРО';
  if (hour >= 12 && hour < 18) return 'ДОБРЫЙ ДЕНЬ';
  if (hour >= 18 && hour < 23) return 'ДОБРЫЙ ВЕЧЕР';
  return 'ДОБРОЙ НОЧИ';
}

function formatNumber(value: number): string {
  return value.toLocaleString('ru-RU');
}

function escapeHtml(text: string): string {
  return text.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
}
