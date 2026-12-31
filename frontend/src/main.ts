/**
 * Visual Merge — точка входа.
 */

import './styles/global.css';
import './styles/terminal.css';
import './styles/app.css';
import './styles/demo.css';
import './styles/racing.css';
import './styles/settings.css';
import './styles/notifications.css';

import { Terminal } from '@/core/terminal';
import { initTelegramFullscreen } from '@/core/telegram';
import { authenticate } from '@/api/auth';
import { createApiRepo } from '@/api/repo';
import { apiFetch } from '@/api/client';
import { applySettings, loadSettings } from '@/settings/store';
import { startNotificationPolling } from '@/ui/components/notifications';
import { ensureToastContainer } from '@/ui/components/toast';
import { initSnow } from '@/ui/components/snow';

import { Router } from '@/ui/router';
import { createHeader } from '@/ui/components/header';
import { createBottomNav, updateBottomNav } from '@/ui/components/bottom-nav';
import { renderMenu } from '@/ui/screens/menu';
import { renderProfile, type ProfileClan } from '@/ui/screens/profile';
import { renderCollection } from '@/ui/screens/collection';
import { renderDrop } from '@/ui/screens/drop';
import { renderDropX10Screen } from '@/ui/screens/drop-x10';
import { renderMarket } from '@/ui/screens/market';
import { renderPvp } from '@/ui/screens/pvp';
import { renderRacing } from '@/ui/screens/racing';
import { renderBank } from '@/ui/screens/bank';
import { renderShop } from '@/ui/screens/shop';
import { renderRating } from '@/ui/screens/rating';
import { renderClan } from '@/ui/screens/clan';
import { renderAuction } from '@/ui/screens/auction';
import { renderTerminal } from '@/ui/screens/terminal';
import { renderPlayer } from '@/ui/screens/player';
import { renderAdvent } from '@/ui/screens/advent';
import { renderFeed } from '@/ui/screens/feed';
import { renderWinterShop } from '@/ui/screens/winter-shop';
import { renderMore } from '@/ui/screens/more';
import { renderRef } from '@/ui/screens/ref';
import { renderPlus } from '@/ui/screens/plus';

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
  role: 'owner' | 'admin' | 'moderator' | 'helper' | 'support' | 'player';
  snowflakes: number;
  badges?: string[];
  custom_title?: string | null;
  clan?: ProfileClan | null;
}

const app = document.getElementById('app');
if (!app) {
  throw new Error('#app not found');
}

applySettings(loadSettings());

window.matchMedia('(prefers-color-scheme: dark)').addEventListener('change', () => {
  const s = loadSettings();
  if (s.theme === 'system') applySettings(s);
});

if (window.Telegram?.WebApp) {
  window.Telegram.WebApp.ready();
  window.Telegram.WebApp.expand();
  initTelegramFullscreen();
}

initSnow();
ensureToastContainer();

let meData: MeData | null = null;
let currentPlayerUsername: string | null = null;
let pendingPlayerUsername: string | null = null;

const screenContainer = document.createElement('div');
screenContainer.className = 'app-screen-container';

const router = new Router(screenContainer);

const header = createHeader(router);
app.appendChild(header);
app.appendChild(screenContainer);

const bottomNav = createBottomNav(router);
app.appendChild(bottomNav);

async function refreshMeData(): Promise<void> {
  try {
    meData = await apiFetch<MeData>('/api/me');
  } catch (e) {
    console.error('[main] failed to refresh /api/me', e);
  }
}

// ─── Роуты ───

router.register('menu', (el) => {
  renderMenu(
    el,
    router,
    meData
      ? {
          username: meData.username,
          balance: meData.balance,
          pvpRating: meData.pvp_rating,
          cardsCount: meData.cards_count,
          collectionValue: meData.collection_value,
          dailyAttempts: meData.daily_attempts,
          dailyStreak: meData.daily_streak,
          snowflakes: meData.snowflakes,
          badges: meData.badges ?? [],
          customTitle: meData.custom_title ?? null,
          plusTier: meData.plus_tier,
        }
      : null,
  );
  updateBottomNav('menu');
});

router.register('profile', (el) => {
  renderProfile(el, meData, router);
  updateBottomNav('profile');
});

router.register('collection', async (el) => {
  await renderCollection(el);
  updateBottomNav('collection');
});

router.register('drop', async (el) => {
  await renderDrop(el, refreshMeData, () => void router.navigate('drop-x10'));
  updateBottomNav('drop');
});

router.register('drop-x10', async (el) => {
  await renderDropX10Screen(el, refreshMeData);
  updateBottomNav('drop');
});

router.register('market', async (el) => {
  await renderMarket(el);
  updateBottomNav('market');
});

router.register('pvp', async (el) => {
  await renderPvp(el);
  updateBottomNav(null);
});

router.register('racing', (el) => {
  const cleanup = renderRacing(el);
  updateBottomNav(null);
  return cleanup;
});

router.register('bank', async (el) => {
  await renderBank(el);
  updateBottomNav(null);
});

router.register('shop', async (el) => {
  await renderShop(el, router);
  updateBottomNav(null);
});

router.register('rating', async (el) => {
  await renderRating(el);
  updateBottomNav(null);
});

router.register('clan', async (el) => {
  await renderClan(el);
  updateBottomNav(null);
});

router.register('auction', async (el) => {
  await renderAuction(el);
  updateBottomNav(null);
});

router.register('terminal', (el) => {
  renderTerminal(el);
  updateBottomNav(null);
});

router.register('advent', async (el) => {
  await renderAdvent(el);
  updateBottomNav(null);
});

router.register('feed', async (el) => {
  await renderFeed(el);
  updateBottomNav(null);
});

router.register('winter-shop', async (el) => {
  await renderWinterShop(el);
  updateBottomNav(null);
});

// ─── Экран чужого профиля ───

router.register('player', async (el) => {
  if (!currentPlayerUsername) {
    el.innerHTML = `
      <div class="empty-state">
        <iconify-icon icon="lucide:user-x" width="48" height="48"></iconify-icon>
        <div class="empty-text">Игрок не выбран</div>
      </div>
    `;
    return;
  }
  await renderPlayer(el, currentPlayerUsername, () => {
    void router.navigate('menu');
  });
  updateBottomNav(null);
});

router.register('more', (el) => {
  renderMore(el, router);
  updateBottomNav(null);
});

router.register('ref', async (el) => {
  await renderRef(el);
  updateBottomNav(null);
});

router.register('plus', async (el) => {
  await renderPlus(el);
  updateBottomNav(null);
});

// ─── Глобальная функция для поиска ───

export function openPlayerProfile(username: string): void {
  currentPlayerUsername = username;
  if (meData) {
    void router.navigate('player');
  } else {
    pendingPlayerUsername = username;
  }
}

(window as unknown as { __vm_open_player?: (u: string) => void }).__vm_open_player = openPlayerProfile;

// ─── Auth ───

(async () => {
  const authResult = await authenticate();

  if (authResult) {
    try {
      meData = await apiFetch<MeData>('/api/me');
    } catch (e) {
      console.error('[main] failed to load /api/me', e);
    }

    const repo = createApiRepo();
    const tempContainer = document.createElement('div');
    const globalTerminal = new Terminal(tempContainer, {});
    globalTerminal.setContext({
      repo,
      print: (html: string) => globalTerminal.print(html),
      user: {
        telegramId: authResult.telegram_id,
        username: authResult.username,
        role: meData?.role ?? 'player',
      },
    });

    (window as unknown as { __vm_terminal?: Terminal }).__vm_terminal = globalTerminal;

    startNotificationPolling(30000);

    if (pendingPlayerUsername) {
      currentPlayerUsername = pendingPlayerUsername;
      pendingPlayerUsername = null;
      await router.navigate('player');
      return;
    }
  }

  await router.navigate('menu');
})();

const originalNavigate = router.navigate.bind(router);
router.navigate = async (name) => {
  await originalNavigate(name);
  updateBottomNav(name);
};
