import type { Router, ScreenName } from '../router';

interface MoreItem {
  screen: ScreenName;
  icon: string;
  label: string;
}

const ITEMS: MoreItem[] = [
  { screen: 'rating', icon: 'lucide:trophy', label: 'Рейтинг' },
  { screen: 'ref', icon: 'lucide:users', label: 'Рефералка' },
  { screen: 'plus', icon: 'lucide:gem', label: 'Indy+' },
  { screen: 'advent', icon: 'lucide:calendar-heart', label: 'Адвент' },
  { screen: 'winter-shop', icon: 'lucide:snowflake', label: 'Зимний магазин' },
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

  const back = document.createElement('button');
  back.className = 'menu-item';
  back.type = 'button';
  back.innerHTML = `
    <iconify-icon icon="lucide:arrow-left" width="24" height="24"></iconify-icon>
    <div class="menu-label">Назад</div>
  `;
  back.addEventListener('click', () => void router.navigate('menu'));
  grid.appendChild(back);

  container.appendChild(grid);
}
