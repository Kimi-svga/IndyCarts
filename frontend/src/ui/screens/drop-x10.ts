import { apiFetch } from '@/api/client';
import { showToast } from '@/ui/components/toast';

interface DropCard {
  name: string;
  rarity: string;
  price: number;
  image_url: string | null;
  max_supply: number | null;
}

interface DropCardResult {
  card: DropCard;
  is_iw: boolean;
  is_cursed?: boolean;
  serial: number | null;
}

interface DropX10Response {
  cards: DropCardResult[];
  total_value: number;
  bonus_money: number;
  attempts_left: number;
  snowflakes_gained: number;
}

interface MeData {
  daily_attempts: number;
}

const RARITY_LABEL: Record<string, string> = {
  basic: 'Basic', rare: 'Rare', epic: 'Epic', mythic: 'Mythic',
  legendary: 'Legendary', limited: 'Limited', season: 'Season',
};

export async function renderDropX10(
  container: HTMLElement,
  onDrop: () => Promise<void>,
): Promise<(attempts: number) => void> {
  const section = document.createElement('section');
  section.className = 'drop-x10';
  section.innerHTML = `
    <div class="drop-x10-title"><iconify-icon icon="lucide:layers" width="18" height="18"></iconify-icon> Дроп ×10</div>
    <div class="drop-x10-stage" hidden>
      <div class="drop-x10-deck" aria-hidden="true"><span></span><span></span><span></span><span></span></div>
      <div class="drop-x10-status">Собираем колоду...</div>
    </div>
    <div class="drop-x10-result" hidden></div>
    <div class="sr-only drop-x10-announcement" role="status" aria-live="polite"></div>
    <button type="button" class="drop-btn drop-x10-btn" disabled>
      <iconify-icon icon="lucide:layers" width="18" height="18"></iconify-icon>
      <span class="drop-x10-btn-label">Загрузка...</span>
    </button>
    <div class="drop-counter drop-x10-counter"></div>
  `;
  container.appendChild(section);

  const stage = section.querySelector<HTMLElement>('.drop-x10-stage');
  const result = section.querySelector<HTMLElement>('.drop-x10-result');
  const button = section.querySelector<HTMLButtonElement>('.drop-x10-btn');
  const label = section.querySelector<HTMLElement>('.drop-x10-btn-label');
  const counter = section.querySelector<HTMLElement>('.drop-x10-counter');
  if (!stage || !result || !button || !label || !counter) return () => undefined;

  let attempts = 0;
  let busy = false;

  const updateButton = () => {
    button.disabled = busy || attempts < 10;
    label.textContent = busy ? 'Собираем колоду...' : attempts >= 10 ? 'Дроп ×10' : 'Нужно 10 попыток';
    counter.innerHTML = `Для запуска нужно <b>10</b> попыток · сейчас <b>${attempts}</b>`;
  };

  const updateCounter = async () => {
    try {
      const me = await apiFetch<MeData>('/api/me');
      attempts = me.daily_attempts;
    } catch (e) {
      console.error('[drop-x10] failed to load me', e);
      counter.textContent = 'Не удалось загрузить попытки';
      button.disabled = true;
      return;
    }
    updateButton();
  };

  await updateCounter();

  const run = async () => {
    if (busy || attempts < 10) return;
    busy = true;
    updateButton();
    result.hidden = true;
    result.innerHTML = '';
    stage.hidden = false;
    stage.classList.add('is-shuffling');

    const animate = animationsEnabled();
    const started = Date.now();
    let data: DropX10Response | null = null;
    let errorMessage: string | null = null;
    try {
      data = await apiFetch<DropX10Response>('/api/drop/x10', { method: 'POST' });
    } catch (e) {
      errorMessage = (e as { message?: string }).message ?? 'Ошибка дропа ×10';
    }

    if (animate) {
      const remaining = Math.max(0, 1800 - (Date.now() - started));
      if (remaining > 0) await wait(remaining);
    }
    stage.classList.remove('is-shuffling');

    if (errorMessage || !data) {
      stage.hidden = true;
      showToast(errorMessage ?? 'Ошибка дропа ×10', 'error');
      busy = false;
      await updateCounter();
      return;
    }

    stage.hidden = true;
    renderResult(result, data);
    const announcement = section.querySelector<HTMLElement>('.drop-x10-announcement');
    if (announcement) announcement.textContent = `Колода собрана: ${data.cards.length} карт`;
    if (animate) await animateCards(result);
    busy = false;
    attempts = data.attempts_left;
    updateButton();
    await onDrop();
  };

  button.addEventListener('click', () => void run());

  return (value: number) => {
    attempts = value;
    updateButton();
  };
}

export async function renderDropX10Screen(
  container: HTMLElement,
  onDrop: () => Promise<void> = async () => undefined,
): Promise<void> {
  await renderDropX10(container, onDrop);
}

function renderResult(container: HTMLElement, data: DropX10Response): void {
  const bonuses: string[] = [];
  if (data.bonus_money > 0) bonuses.push(`+${formatNumber(data.bonus_money)} монет`);
  if (data.snowflakes_gained > 0) bonuses.push(`+${data.snowflakes_gained} снежинок`);

  container.innerHTML = `
    <div class="drop-x10-summary">
      <div class="drop-x10-summary-deck" aria-hidden="true"><span></span><span></span><span></span></div>
      <div class="drop-x10-summary-body">
        <div class="drop-x10-summary-title">Колода собрана</div>
        <div class="drop-x10-summary-sub">${data.cards.length} карт в колоде</div>
      </div>
      <div class="drop-x10-summary-value"><iconify-icon icon="lucide:coins" width="16" height="16" aria-hidden="true"></iconify-icon> ${formatNumber(data.total_value)}</div>
    </div>
    ${bonuses.length ? `<div class="drop-x10-bonuses">${bonuses.join(' · ')}</div>` : ''}
    <div class="drop-x10-grid">${data.cards.map(createCard).join('')}</div>
  `;
  container.hidden = false;
}

function createCard(item: DropCardResult, index: number): string {
  const card = item.card;
  const rarity = rarityClass(card.rarity);
  const image = card.image_url
    ? `<img src="${escapeAttr(card.image_url)}" alt="${escapeHtml(card.name)}" loading="lazy" />`
    : '<iconify-icon icon="lucide:car" width="42" height="42"></iconify-icon>';
  const iw = item.is_iw ? '<span class="drop-x10-card-badge drop-x10-card-iw">IW</span>' : '';
  const cursed = item.is_cursed ? '<span class="drop-x10-card-badge drop-x10-card-cursed">Cursed</span>' : '';
  const serial = item.serial !== null
    ? `<div class="drop-x10-card-serial">№ ${item.serial}${card.max_supply ? ` / ${card.max_supply}` : ''}</div>`
    : '';

  return `
    <article class="drop-x10-card ${rarity}" style="--drop-index:${index}">
      <div class="drop-x10-card-visual">${image}${iw}${cursed}</div>
      <div class="drop-x10-card-name" title="${escapeAttr(card.name)}">${escapeHtml(card.name)}</div>
      <div class="drop-x10-card-meta">
        <span class="drop-x10-card-rarity ${rarity}">${escapeHtml(RARITY_LABEL[card.rarity] ?? card.rarity)}</span>
        <span class="drop-x10-card-price"><iconify-icon icon="lucide:coins" width="12" height="12" aria-hidden="true"></iconify-icon> ${formatNumber(card.price)}</span>
      </div>
      ${serial}
    </article>
  `;
}

async function animateCards(container: HTMLElement): Promise<void> {
  if (typeof Element === 'undefined' || typeof Element.prototype.animate !== 'function') return;
  const origin = container.querySelector<HTMLElement>('.drop-x10-summary') ?? container;
  const originRect = origin.getBoundingClientRect();
  const cards = Array.from(container.querySelectorAll<HTMLElement>('.drop-x10-card'));
  const animations = cards.map((card, index) => {
    const rect = card.getBoundingClientRect();
    const x = originRect.left + originRect.width / 2 - (rect.left + rect.width / 2);
    const y = originRect.top + originRect.height / 2 - (rect.top + rect.height / 2);
    const rotation = index % 2 === 0 ? -16 : 16;
    return card.animate([
      { transform: `translate(${x}px, ${y}px) rotate(${rotation}deg) scale(0.2)`, opacity: 0 },
      { transform: 'translate(0, 0) rotate(0deg) scale(1)', opacity: 1 },
    ], {
      duration: 620,
      delay: index * 70,
      easing: 'cubic-bezier(0.2, 0.8, 0.2, 1)',
      fill: 'backwards',
    });
  });
  await Promise.all(animations.map((animation) => animation.finished.catch(() => undefined)));
}

function animationsEnabled(): boolean {
  return document.documentElement.dataset.animations !== 'off'
    && !window.matchMedia('(prefers-reduced-motion: reduce)').matches;
}

function rarityClass(rarity: string): string {
  return Object.prototype.hasOwnProperty.call(RARITY_LABEL, rarity) ? rarity : 'basic';
}

function formatNumber(value: number): string {
  return value.toLocaleString('ru-RU');
}

function wait(ms: number): Promise<void> {
  return new Promise((resolve) => window.setTimeout(resolve, ms));
}

function escapeHtml(text: string): string {
  return text.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
}

function escapeAttr(text: string): string {
  return escapeHtml(text).replace(/"/g, '&quot;').replace(/'/g, '&#39;');
}
