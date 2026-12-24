import type { Router } from '../router';
import { createBentoGrid, type BentoItem } from '../components/bento';

const ITEMS: BentoItem[] = [
  { screen: 'drop', icon: 'lucide:gift', label: 'Дроп', description: 'Карты и колода ×10' },
  { screen: 'market', icon: 'lucide:trending-up', label: 'Биржа', description: 'Покупка карт' },
  { screen: 'racing', icon: 'lucide:flag', label: 'Бета: Гонки', description: 'Один игрок · time trial' },
  { screen: 'rating', icon: 'lucide:trophy', label: 'Рейтинг', description: 'Топ игроков' },
  { screen: 'ref', icon: 'lucide:users', label: 'Рефералка', description: 'Друзья и награды' },
  { screen: 'plus', icon: 'lucide:gem', label: 'Indy+', description: 'Преимущества подписки', size: 'wide' },
  { screen: 'advent', icon: 'lucide:calendar-heart', label: 'Адвент', description: 'Ежедневные награды', size: 'tall' },
  { screen: 'winter-shop', icon: 'lucide:snowflake', label: 'Зимний магазин', description: 'Товары за снежинки', size: 'wide' },
  { screen: 'menu', icon: 'lucide:arrow-left', label: 'Назад', description: 'В главное меню', size: 'wide' },
];

export function renderMore(container: HTMLElement, router: Router): void {
  const title = document.createElement('div');
  title.className = 'info-card-title';
  title.style.padding = '0 4px';
  title.innerHTML = `
    <iconify-icon icon="lucide:layout-grid" width="18" height="18"></iconify-icon>
    ЕЩЁ
  `;
  container.appendChild(title);
  container.appendChild(createBentoGrid(ITEMS, router));
}
