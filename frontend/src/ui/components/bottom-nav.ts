/**
 * Bottom navigation — главная, карты, дроп и профиль.
 */

import type { Router, ScreenName } from '../router';

interface NavItem {
  name: ScreenName;
  icon: string;
  label: string;
}

const ITEMS: NavItem[] = [
  { name: 'menu', icon: 'lucide:home', label: 'Главная' },
  { name: 'collection', icon: 'lucide:layers', label: 'Карты' },
  { name: 'drop', icon: 'lucide:gift', label: 'Дроп' },
  { name: 'profile', icon: 'lucide:user', label: 'Профиль' },
];

export function createBottomNav(router: Router): HTMLElement {
  const nav = document.createElement('nav');
  nav.className = 'app-bottom-nav bottom-nav';

  for (const item of ITEMS) {
    const btn = document.createElement('button');
    btn.className = 'app-nav-item nav-item';
    btn.dataset.nav = item.name;
    btn.type = 'button';
    btn.innerHTML = `
      <iconify-icon icon="${item.icon}" class="nav-icon" width="20" height="20"></iconify-icon>
      <span class="app-nav-label nav-label">${item.label}</span>
    `;

    btn.addEventListener('click', () => {
      void router.navigate(item.name);
    });

    nav.appendChild(btn);
  }

  return nav;
}

export function updateBottomNav(active: ScreenName | null): void {
  document.querySelectorAll('.app-nav-item').forEach((el) => {
    const nav = (el as HTMLElement).dataset.nav;
    el.classList.toggle('active', nav === active);
  });
}
