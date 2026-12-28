/**
 * Универсальная модалка снизу.
 */

export interface ModalAction {
  label: string;
  icon?: string;
  variant?: 'default' | 'primary' | 'danger';
  onClick: () => void | Promise<void>;
}

export class Modal {
  private overlay: HTMLElement;
  private modalEl: HTMLElement;
  private contentEl: HTMLElement;
  private previousFocus: HTMLElement | null = null;

  constructor() {
    this.overlay = document.createElement('div');
    this.overlay.className = 'modal-overlay';

    this.modalEl = document.createElement('div');
    this.modalEl.className = 'modal';
    this.modalEl.setAttribute('role', 'dialog');
    this.modalEl.setAttribute('aria-modal', 'true');
    this.modalEl.setAttribute('aria-label', 'Диалог');
    this.modalEl.tabIndex = -1;

    const handle = document.createElement('div');
    handle.className = 'modal-handle';

    this.contentEl = document.createElement('div');
    this.contentEl.className = 'modal-content';

    this.modalEl.appendChild(handle);
    this.modalEl.appendChild(this.contentEl);
    this.overlay.appendChild(this.modalEl);

    this.overlay.addEventListener('click', (event) => {
      if (event.target === this.overlay) this.close();
    });
    this.overlay.addEventListener('keydown', (event) => this.handleKeydown(event));
  }

  get element(): HTMLElement {
    return this.overlay;
  }

  open(): void {
    if (this.overlay.classList.contains('visible')) {
      requestAnimationFrame(() => this.modalEl.focus());
      return;
    }

    this.previousFocus = document.activeElement instanceof HTMLElement
      ? document.activeElement
      : null;
    if (!this.overlay.isConnected) document.body.appendChild(this.overlay);
    this.overlay.classList.add('visible');
    document.getElementById('app')?.setAttribute('inert', '');

    requestAnimationFrame(() => {
      const target = this.modalEl.querySelector<HTMLElement>(
        'input:not([disabled]), select:not([disabled]), textarea:not([disabled]), button:not([disabled])',
      ) ?? this.modalEl;
      target.focus();
    });
  }

  close(): void {
    this.overlay.classList.remove('visible');
    this.overlay.remove();
    this.contentEl.innerHTML = '';

    if (!document.querySelector('.modal-overlay.visible')) {
      document.getElementById('app')?.removeAttribute('inert');
    }
    this.previousFocus?.focus();
    this.previousFocus = null;
  }

  showCard(
    card: {
      id: number;
      name: string;
      rarity: string;
      team: string | null;
      year: number | null;
      price: number;
      image_url: string | null;
      count: number;
    },
    actions: ModalAction[],
  ): void {
    const rarityLabels: Record<string, string> = {
      basic: 'Basic',
      rare: 'Rare',
      epic: 'Epic',
      mythic: 'Mythic',
      legendary: 'Legendary',
      limited: 'Limited',
      season: 'Season',
    };

    const imageHtml = card.image_url
      ? `<img src="${card.image_url}" alt="${this.escape(card.name)}" />`
      : '<iconify-icon icon="lucide:car" width="64" height="64"></iconify-icon>';

    this.contentEl.innerHTML = `
      <div class="modal-card-image ${card.rarity}">
        ${imageHtml}
      </div>
      <div class="modal-card-title">
        ${this.escape(card.name)}
      </div>
      <div class="modal-card-meta">
        <span class="modal-card-rarity">${rarityLabels[card.rarity] ?? card.rarity}</span>
        ${card.team ? `<span class="modal-card-team">${this.escape(card.team)}</span>` : ''}
        ${card.year ? `<span class="modal-card-year">${card.year}</span>` : ''}
      </div>
      <div class="modal-card-price">
        <iconify-icon icon="lucide:coins" width="14" height="14" aria-hidden="true"></iconify-icon> ${card.price.toLocaleString('ru-RU')}
      </div>
      ${card.count > 1 ? `<div class="modal-card-count">У тебя: ×${card.count}</div>` : ''}
      <div class="modal-actions"></div>
    `;
    this.setLabel(card.name);

    const actionsEl = this.contentEl.querySelector('.modal-actions');
    if (!actionsEl) return;

    for (const action of actions) {
      const btn = document.createElement('button');
      btn.className = `modal-action ${action.variant ?? 'default'}`;
      btn.innerHTML = `
        ${action.icon ? `<iconify-icon icon="${action.icon}" width="16" height="16"></iconify-icon>` : ''}
        <span>${action.label}</span>
      `;

      btn.addEventListener('click', async () => {
        await action.onClick();
      });

      actionsEl.appendChild(btn);
    }

    this.open();
  }

  show(html: string): void {
    this.contentEl.innerHTML = html;
    const title = this.contentEl.querySelector<HTMLElement>('.modal-title, .modal-card-title');
    this.setLabel(title?.textContent?.trim() || 'Диалог');
    this.open();
  }

  private setLabel(label: string): void {
    this.modalEl.setAttribute('aria-label', label);
  }

  private handleKeydown(event: KeyboardEvent): void {
    if (event.key === 'Escape') {
      event.preventDefault();
      this.close();
      return;
    }
    if (event.key !== 'Tab') return;

    const focusable = Array.from(this.modalEl.querySelectorAll<HTMLElement>(
      'button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex="0"]',
    )).filter((element) => element.offsetParent !== null);
    if (focusable.length === 0) {
      event.preventDefault();
      this.modalEl.focus();
      return;
    }

    const first = focusable[0];
    const last = focusable[focusable.length - 1];
    if (event.shiftKey && document.activeElement === first) {
      event.preventDefault();
      last.focus();
    } else if (!event.shiftKey && document.activeElement === last) {
      event.preventDefault();
      first.focus();
    }
  }

  private escape(text: string): string {
    return text
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;');
  }
}
