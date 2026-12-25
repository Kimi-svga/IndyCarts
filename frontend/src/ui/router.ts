/**
 * Простой роутер для экранов.
 */

export type ScreenName =
  // Основные
  | 'menu'
  | 'profile'
  | 'collection'
  | 'drop'
  | 'drop-x10'
  | 'market'
  | 'pvp'
  | 'bank'
  | 'shop'
  | 'rating'
  | 'clan'
  | 'auction'
  | 'feed'
  | 'more'
  // Админка
  | 'terminal'
  | 'player'
  // Дополнительные разделы
  | 'ref'
  | 'plus'
  | 'racing'
  // Зимний ивент
  | 'advent'
  | 'winter-shop';

type ScreenHandler = (
  container: HTMLElement,
) => void | (() => void) | Promise<void | (() => void)>;

const SUB_TITLES: Partial<Record<ScreenName, string>> = {
  collection: 'Карты',
  drop: 'Дроп',
  'drop-x10': 'Дроп ×10',
  market: 'Биржа',
  auction: 'Аукцион',
  pvp: 'PvP',
  bank: 'Банк',
  clan: 'Кланы',
  rating: 'Рейтинг',
  shop: 'Магазин',
  advent: 'Адвент',
  feed: 'Активность',
  'winter-shop': 'Зимний магазин',
  more: 'Ещё',
  ref: 'Рефералы',
  plus: 'INDY+',
  racing: 'Бета: Гонки',
  terminal: 'Терминал',
  player: 'Профиль игрока',
};

export class Router {
  private screens = new Map<ScreenName, ScreenHandler>();
  private current: ScreenName | null = null;
  private cleanup: (() => void) | null = null;
  private container: HTMLElement;

  constructor(container: HTMLElement) {
    this.container = container;
  }

  register(name: ScreenName, handler: ScreenHandler): void {
    this.screens.set(name, handler);
  }

  async navigate(name: ScreenName): Promise<void> {
    const handler = this.screens.get(name);
    if (!handler) {
      console.warn(`[router] screen not found: ${name}`);
      return;
    }

    this.current = name;
    this.cleanup?.();
    this.cleanup = null;
    this.container.innerHTML = '';

    const screenEl = document.createElement('div');
    screenEl.className = 'screen active';
    screenEl.dataset.screen = name;
    this.container.appendChild(screenEl);

    const title = SUB_TITLES[name];
    let subHeader = title && name !== 'menu' && name !== 'profile'
      ? createSubHeader(title, () => void this.navigate('menu'))
      : null;
    if (subHeader) screenEl.appendChild(subHeader);

    const cleanup = await handler(screenEl);
    if (typeof cleanup === 'function') this.cleanup = cleanup;

    if (subHeader) {
      if (!subHeader.isConnected) {
        subHeader = createSubHeader(title ?? '', () => void this.navigate('menu'));
        screenEl.prepend(subHeader);
      }
      const content = document.createElement('div');
      content.className = 'sub-content';
      for (const node of Array.from(screenEl.childNodes)) {
        if (node !== subHeader) content.appendChild(node);
      }
      screenEl.appendChild(content);
    }

    window.scrollTo({ top: 0, behavior: 'smooth' });
  }

  getCurrent(): ScreenName | null {
    return this.current;
  }
}

function createSubHeader(title: string, onBack: () => void): HTMLElement {
  const header = document.createElement('div');
  header.className = 'sub-header';

  const back = document.createElement('button');
  back.className = 'back-btn';
  back.type = 'button';
  back.setAttribute('aria-label', 'Назад');
  back.innerHTML = '<iconify-icon icon="lucide:arrow-left" width="18" height="18"></iconify-icon>';
  back.addEventListener('click', onBack);

  const titleEl = document.createElement('div');
  titleEl.className = 'sub-title';
  titleEl.textContent = title;

  header.append(back, titleEl);
  return header;
}
