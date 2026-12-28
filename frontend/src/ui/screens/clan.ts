import { apiFetch } from '@/api/client';
import { Modal } from '../components/modal';
import { showToast } from '../components/toast';
import { CLAN_BADGES, CLAN_BADGE_LABELS, clanBadgeIcon } from '../components/clan-badge';

interface ClanBonuses {
  drop_bonus: number;
  money_bonus: number;
  auction_discount: number;
  extra_attempts: number;
  max_members: number;
  level: number;
}

interface ClanInfo {
  id: number;
  name: string;
  tag: string;
  description: string | null;
  level: number;
  xp: number;
  treasury: number;
  season_score: number;
  members_count: number;
  is_open: boolean;
  owner: string;
  badge: string;
  is_owner?: boolean;
  can_customize_badge?: boolean;
  upgrades: Record<string, number>;
  boost: { type: string; expires_at: string; active: boolean } | null;
  bonuses: ClanBonuses;
}

interface MyClan {
  clan: ClanInfo | null;
  role: string | null;
}

interface DailyTask {
  key: string;
  name: string;
  limit: number;
  score: number;
  progress: number;
  points: number;
  completed: boolean;
}

interface DailyNorm {
  daily_score: number;
  claimed: boolean;
  claimed_points: number;
  can_claim: boolean;
  tasks: DailyTask[];
}

interface CupInfo {
  season: { number: number; ends_at: string; days_left: number };
  top: Array<{ position: number; id: number; name: string; tag: string; score: number; members_count: number }>;
}

interface ClanConfig {
  upgrades: Record<string, { name: string; description: string; max_level: number; base_cost: number }>;
  boosts: Record<string, { name: string; description: string; cost: number; duration_days: number }>;
}

interface GarageProfile {
  bolide: {
    id: string;
    name: string;
    level: number;
    xp: number;
    max_level: number;
    upgrade_cost: number;
    available_ids: string[];
  };
  pilot: {
    id: string;
    name: string;
    team: string | null;
    number: number | null;
    level: number;
    xp: number;
    max_level: number;
    upgrade_cost: number;
    available_ids: string[];
  };
  power: number;
}

interface ClanMemberInfo {
  user_id: number;
  username: string;
  first_name: string | null;
  role: string;
  contribution: number;
  joined_at: string | null;
  bolide_level: number;
  pilot_level: number;
  power: number;
}

export async function renderClan(container: HTMLElement): Promise<void> {
  const title = document.createElement('div');
  title.className = 'info-card-title clan-screen-title';
  title.innerHTML = '<iconify-icon icon="lucide:shield" width="18" height="18"></iconify-icon> Кланы';
  container.appendChild(title);

  const content = document.createElement('div');
  container.appendChild(content);

  const render = async () => {
    content.innerHTML = '<div class="empty-state">Загрузка...</div>';
    try {
      const [my, allClans, cup, config] = await Promise.all([
        apiFetch<MyClan>('/api/clan/my'),
        apiFetch<ClanInfo[]>('/api/clan/list'),
        apiFetch<CupInfo>('/api/clan/cup'),
        apiFetch<ClanConfig>('/api/clan/config'),
      ]);
      const daily = my.clan
        ? await apiFetch<DailyNorm>('/api/clan/daily').catch(() => null)
        : null;
      if (my.clan) {
        renderMyClan(content, my, daily, cup, config, render);
      } else {
        renderDirectory(content, allClans, cup, render);
      }
    } catch {
      content.innerHTML = '<div class="empty-state">Ошибка загрузки кланов</div>';
    }
  };

  await render();
}

function renderMyClan(
  content: HTMLElement,
  my: MyClan,
  daily: DailyNorm | null,
  cup: CupInfo,
  config: ClanConfig,
  onUpdate: () => Promise<void>,
): void {
  const clan = my.clan;
  if (!clan) return;
  const bonuses = clan.bonuses ?? fallbackBonuses(clan.level);
  const canManage = my.role === 'leader' || my.role === 'officer';
  content.innerHTML = `
    <div class="clan-hero">
      <div class="clan-hero-badge">${clanBadgeIcon(clan.badge)}</div>
      <div class="clan-tag-name">[${escapeHtml(clan.tag)}] ${escapeHtml(clan.name)}</div>
      <div class="clan-meta">Уровень ${clan.level} · ${clan.members_count} участников · ${clan.is_open ? 'открыт' : 'по приглашениям'}</div>
      <div class="clan-stats">
        <div class="clan-stat"><div class="clan-stat-value">${clan.xp.toLocaleString('ru-RU')}</div><div class="clan-stat-label">XP</div></div>
        <div class="clan-stat"><div class="clan-stat-value">${clan.treasury.toLocaleString('ru-RU')}</div><div class="clan-stat-label">Казна</div></div>
        <div class="clan-stat"><div class="clan-stat-value">${clan.season_score.toLocaleString('ru-RU')}</div><div class="clan-stat-label">Сезон</div></div>
      </div>
      <div class="clan-role">Твоя роль: ${roleLabel(my.role)}</div>
      ${clan.description ? `<div class="clan-description">${escapeHtml(clan.description)}</div>` : ''}
    </div>

    <div class="clan-actions">
      <button class="clan-btn primary" data-clan-action="deposit">Внести в казну</button>
      <button class="clan-btn" data-clan-action="garage">Мой гараж</button>
      <button class="clan-btn" data-clan-action="members">Состав</button>
      <button class="clan-btn" data-clan-action="cup">Кубок S${cup.season.number}</button>
      ${my.role === 'leader' ? '<button class="clan-btn" data-clan-action="settings">Настройки</button>' : ''}
      ${canManage ? '<button class="clan-btn" data-clan-action="upgrades">Улучшения</button><button class="clan-btn" data-clan-action="boosts">Бусты</button>' : ''}
    </div>

    <div class="info-card">
      <div class="info-card-title">Бонусы клана</div>
      <div class="info-row"><span>Дроп</span><span class="green">+${(bonuses.drop_bonus * 100).toFixed(0)}%</span></div>
      <div class="info-row"><span>Монеты</span><span class="green">+${(bonuses.money_bonus * 100).toFixed(0)}%</span></div>
      <div class="info-row"><span>Аукцион</span><span class="blue">−${bonuses.auction_discount.toFixed(1)}%</span></div>
      <div class="info-row"><span>Попытки</span><span>+${bonuses.extra_attempts}</span></div>
      <div class="info-row"><span>Лимит</span><span>${bonuses.max_members}</span></div>
    </div>

    <div class="info-card">
      <div class="info-card-title">Суточная норма</div>
      ${daily ? `
        ${daily.tasks.map((task) => `<div class="info-row"><span><iconify-icon icon="lucide:${task.completed ? 'check' : 'clock'}" width="14" height="14" aria-hidden="true"></iconify-icon> ${escapeHtml(task.name)}</span><span>${task.progress}/${task.limit} · +${task.points}</span></div>`).join('')}
        <div class="info-row clan-daily-total"><span>Заработано</span><b>${daily.daily_score} очков</b></div>
        ${daily.can_claim ? '<button class="clan-btn primary" data-clan-action="claim">Получить норму</button>' : '<div class="clan-muted">Норма получена или ещё не заработана</div>'}
      ` : '<div class="clan-muted">Не удалось загрузить норму</div>'}
    </div>

    <div class="info-card">
      <div class="info-card-title">Сезон S${cup.season.number} · ${cup.season.days_left} дней</div>
      ${cup.top.slice(0, 3).map((item) => `<div class="info-row"><span>${item.position}. [${escapeHtml(item.tag)}] ${escapeHtml(item.name)}</span><span>${item.score}</span></div>`).join('') || '<div class="clan-muted">Пока нет кланов</div>'}
    </div>
  `;
  bindClanActions(content, my, config, onUpdate);
}

function renderDirectory(
  content: HTMLElement,
  clans: ClanInfo[],
  cup: CupInfo,
  onUpdate: () => Promise<void>,
): void {
  content.innerHTML = `
    <div class="clan-actions">
      <button class="clan-btn primary" data-clan-action="create">Создать клан</button>
      <button class="clan-btn" data-clan-action="garage">Мой гараж</button>
      <button class="clan-btn" data-clan-action="cup">Кубок S${cup.season.number}</button>
    </div>
    <div class="info-card-title clan-section-title">Все кланы</div>
    <div class="clan-list">
      ${clans.length === 0 ? '<div class="empty-state">Кланов нет</div>' : clans.map((clan) => clanCard(clan)).join('')}
    </div>
  `;
  bindClanActions(content, null, null, onUpdate);
}

function clanCard(clan: ClanInfo): string {
  return `
    <div class="clan-item">
      <div class="clan-item-badge">${clanBadgeIcon(clan.badge)}</div>
      <div class="clan-item-tag">[${escapeHtml(clan.tag)}]</div>
      <div class="clan-item-info">
        <div class="clan-item-name">${escapeHtml(clan.name)}</div>
        <div class="clan-item-meta">ур.${clan.level} · ${clan.members_count} участников · ${clan.season_score} оч. · ${clan.is_open ? 'Открытый' : 'Закрытый'}</div>
      </div>
      <button class="clan-mini-btn" data-members-id="${clan.id}">Состав</button>
      ${clan.is_open ? `<button class="clan-mini-btn primary" data-join-id="${clan.id}">Вступить</button>` : ''}
    </div>
  `;
}

function bindClanActions(
  content: HTMLElement,
  my: MyClan | null,
  config: ClanConfig | null,
  onUpdate: () => Promise<void>,
): void {
  content.querySelectorAll<HTMLElement>('[data-clan-action]').forEach((button) => {
    button.addEventListener('click', async () => {
      const action = button.dataset.clanAction;
      if (action === 'create') return openCreateClanModal(onUpdate);
      if (action === 'garage') return openGarageModal(new Modal(), onUpdate);
      if (action === 'cup') return openCupModal();
      if (action === 'members' && my?.clan) return openMembersModal(my.clan.id);
      if (action === 'deposit' && my?.clan) return openDepositModal(onUpdate);
      if (action === 'settings' && my?.clan) return openSettingsModal(my.clan, onUpdate);
      if (action === 'upgrades' && my?.clan && config) return openUpgradesModal(my.clan, config, onUpdate);
      if (action === 'boosts' && my?.clan && config) return openBoostsModal(my.clan, config, onUpdate);
      if (action === 'claim') {
        try {
          await apiFetch('/api/clan/daily/claim', { method: 'POST' });
          showToast('Норма отправлена в кубок', 'success');
          await onUpdate();
        } catch (error) {
          showToast(errorMessage(error), 'error');
        }
      }
    });
  });
  content.querySelectorAll<HTMLElement>('[data-members-id]').forEach((button) => {
    button.addEventListener('click', () => openMembersModal(Number(button.dataset.membersId)));
  });
  content.querySelectorAll<HTMLElement>('[data-join-id]').forEach((button) => {
    button.addEventListener('click', async () => {
      try {
        await apiFetch('/api/clan/join', {
          method: 'POST',
          body: JSON.stringify({ clan_id: Number(button.dataset.joinId) }),
        });
        showToast('Ты в клане', 'success');
        await onUpdate();
      } catch (error) {
        showToast(errorMessage(error), 'error');
      }
    });
  });
}

async function openMembersModal(clanId: number): Promise<void> {
  const modal = new Modal();
  modal.show('<div class="modal-title">Загрузка состава...</div>');
  try {
    const data = await apiFetch<{ clan: ClanInfo; members: ClanMemberInfo[] }>(`/api/clan/${clanId}/members`);
    modal.show(`
      <div class="modal-title">[${escapeHtml(data.clan.tag)}] ${escapeHtml(data.clan.name)}</div>
      <div class="modal-subtitle">${data.members.length} участников</div>
      <div class="clan-member-list">
        ${data.members.map((member) => `<div class="clan-member-row"><span>${roleLabel(member.role)} @${escapeHtml(member.username)}</span><span>${member.power} · ${member.contribution.toLocaleString('ru-RU')}</span></div>`).join('')}
      </div>
      <div class="modal-actions"><button class="modal-action default" data-modal-close>Закрыть</button></div>
    `);
    bindModalClose(modal);
  } catch (error) {
    modal.show(`<div class="modal-title">Ошибка</div><div class="modal-subtitle">${escapeHtml(errorMessage(error))}</div>`);
    bindModalClose(modal);
  }
}

async function openCupModal(): Promise<void> {
  const modal = new Modal();
  try {
    const cup = await apiFetch<CupInfo>('/api/clan/cup');
    modal.show(`
      <div class="modal-title">Кубок конструкторов S${cup.season.number}</div>
      <div class="modal-subtitle">Осталось ${cup.season.days_left} дней · сезон 30 дней</div>
      <div class="clan-member-list">${cup.top.map((item) => `<div class="clan-member-row"><span>${item.position}. [${escapeHtml(item.tag)}] ${escapeHtml(item.name)}</span><b>${item.score}</b></div>`).join('') || '<div class="clan-muted">Пока нет кланов</div>'}</div>
      <div class="modal-actions"><button class="modal-action default" data-modal-close>Закрыть</button></div>
    `);
    bindModalClose(modal);
  } catch (error) {
    modal.show(`<div class="modal-title">Ошибка</div><div class="modal-subtitle">${escapeHtml(errorMessage(error))}</div>`);
    bindModalClose(modal);
  }
}

function openDepositModal(onUpdate: () => Promise<void>): void {
  const modal = new Modal();
  modal.show(`
    <div class="modal-title">Вклад в казну</div>
    <input type="number" min="100" id="clan-deposit-amount" class="modal-input" placeholder="Минимум 100" />
    <div class="modal-actions"><button class="modal-action primary" id="clan-deposit-confirm">Внести</button><button class="modal-action default" data-modal-close>Отмена</button></div>
  `);
  bindModalClose(modal);
  document.getElementById('clan-deposit-confirm')?.addEventListener('click', async () => {
    const input = document.getElementById('clan-deposit-amount') as HTMLInputElement | null;
    const amount = Number(input?.value);
    if (!Number.isFinite(amount) || amount < 100) return showToast('Минимум 100 монет', 'error');
    try {
      await apiFetch('/api/clan/deposit', { method: 'POST', body: JSON.stringify({ amount }) });
      modal.close();
      showToast('Взнос принят', 'success');
      await onUpdate();
    } catch (error) {
      showToast(errorMessage(error), 'error');
    }
  });
}

function openUpgradesModal(clan: ClanInfo, config: ClanConfig, onUpdate: () => Promise<void>): void {
  const modal = new Modal();
  modal.show(`
    <div class="modal-title">Улучшения клана</div>
    <div class="modal-subtitle">Казна: ${clan.treasury.toLocaleString('ru-RU')}</div>
    ${Object.entries(config.upgrades).map(([key, item]) => {
      const level = clan.upgrades[key] ?? 0;
      const cost = item.base_cost * (level + 1);
      return `<div class="clan-config-row"><div><b>${escapeHtml(item.name)} ${level}/${item.max_level}</b><div class="clan-muted">${escapeHtml(item.description)}</div></div><button class="clan-mini-btn primary" data-upgrade="${key}" ${level >= item.max_level ? 'disabled' : ''}>${level >= item.max_level ? 'Макс.' : `${cost.toLocaleString('ru-RU')} монет`}</button></div>`;
    }).join('')}
    <div class="modal-actions"><button class="modal-action default" data-modal-close>Закрыть</button></div>
  `);
  bindModalClose(modal);
  modal.element.querySelectorAll<HTMLButtonElement>('[data-upgrade]').forEach((button) => {
    button.addEventListener('click', async () => {
      try {
        await apiFetch('/api/clan/upgrades', { method: 'POST', body: JSON.stringify({ upgrade_type: button.dataset.upgrade }) });
        modal.close();
        showToast('Улучшение куплено', 'success');
        await onUpdate();
      } catch (error) {
        showToast(errorMessage(error), 'error');
      }
    });
  });
}

function openBoostsModal(clan: ClanInfo, config: ClanConfig, onUpdate: () => Promise<void>): void {
  const modal = new Modal();
  modal.show(`
    <div class="modal-title">Бусты клана</div>
    <div class="modal-subtitle">Казна: ${clan.treasury.toLocaleString('ru-RU')}</div>
    ${Object.entries(config.boosts).map(([key, item]) => `<div class="clan-config-row"><div><b>${escapeHtml(item.name)}</b><div class="clan-muted">${escapeHtml(item.description)} · ${item.duration_days} дней</div></div><button class="clan-mini-btn primary" data-boost="${key}">${item.cost.toLocaleString('ru-RU')} монет</button></div>`).join('')}
    <div class="modal-actions"><button class="modal-action default" data-modal-close>Закрыть</button></div>
  `);
  bindModalClose(modal);
  modal.element.querySelectorAll<HTMLButtonElement>('[data-boost]').forEach((button) => {
    button.addEventListener('click', async () => {
      try {
        await apiFetch('/api/clan/boosts', { method: 'POST', body: JSON.stringify({ boost_type: button.dataset.boost }) });
        modal.close();
        showToast('Буст активирован', 'success');
        await onUpdate();
      } catch (error) {
        showToast(errorMessage(error), 'error');
      }
    });
  });
}

function openSettingsModal(clan: ClanInfo, onUpdate: () => Promise<void>): void {
  const modal = new Modal();
  modal.show(`
    <div class="modal-title">Настройки клана</div>
    <input id="clan-settings-name" class="modal-input" value="${escapeHtml(clan.name)}" placeholder="Название" />
    <input id="clan-settings-tag" class="modal-input" value="${escapeHtml(clan.tag)}" placeholder="Тег" />
    <textarea id="clan-settings-description" class="modal-input" placeholder="Описание">${escapeHtml(clan.description ?? '')}</textarea>
    <label class="clan-checkbox"><input type="checkbox" id="clan-settings-open" ${clan.is_open ? 'checked' : ''} /> Открытый набор</label>
    ${clan.can_customize_badge ? `<select id="clan-settings-badge" class="modal-input">${CLAN_BADGES.map((badge) => `<option value="${badge}" ${badge === clan.badge ? 'selected' : ''}>${CLAN_BADGE_LABELS[badge]}</option>`).join('')}</select>` : ''}
    <div class="modal-actions"><button class="modal-action primary" id="clan-settings-save">Сохранить</button><button class="modal-action default" data-modal-close>Отмена</button></div>
  `);
  bindModalClose(modal);
  document.getElementById('clan-settings-save')?.addEventListener('click', async () => {
    const body: Record<string, string | boolean> = {
      name: (document.getElementById('clan-settings-name') as HTMLInputElement).value,
      tag: (document.getElementById('clan-settings-tag') as HTMLInputElement).value,
      description: (document.getElementById('clan-settings-description') as HTMLTextAreaElement).value,
      is_open: (document.getElementById('clan-settings-open') as HTMLInputElement).checked,
    };
    const badge = document.getElementById('clan-settings-badge') as HTMLSelectElement | null;
    if (badge) body.badge = badge.value;
    try {
      await apiFetch('/api/clan/settings', { method: 'POST', body: JSON.stringify(body) });
      modal.close();
      showToast('Настройки сохранены', 'success');
      await onUpdate();
    } catch (error) {
      showToast(errorMessage(error), 'error');
    }
  });
}

async function openGarageModal(
  modal = new Modal(),
  onUpdate?: () => Promise<void>,
): Promise<void> {
  modal.show('<div class="modal-title">Загрузка гаража...</div>');
  try {
    const profile = await apiFetch<GarageProfile>('/api/garage');
    renderGarageModal(modal, profile, onUpdate);
  } catch (error) {
    modal.show(`<div class="modal-title">Ошибка</div><div class="modal-subtitle">${escapeHtml(errorMessage(error))}</div>`);
    bindModalClose(modal);
  }
}

function renderGarageModal(
  modal: Modal,
  profile: GarageProfile,
  onUpdate?: () => Promise<void>,
): void {
  modal.show(`
    <div class="modal-title">Мой гараж · сила ${profile.power}</div>
    <div class="modal-subtitle">В клане прокачка оплачивается из казны, без клана — с личного баланса</div>
    <div class="clan-config-row"><div><b>${escapeHtml(profile.bolide.name)} · ур. ${profile.bolide.level}</b><div class="clan-muted">Болид · ${profile.bolide.xp.toLocaleString('ru-RU')} XP</div></div><button class="clan-mini-btn primary" data-garage-upgrade="bolide" ${profile.bolide.level >= profile.bolide.max_level ? 'disabled' : ''}>${profile.bolide.level >= profile.bolide.max_level ? 'Макс.' : `${profile.bolide.upgrade_cost.toLocaleString('ru-RU')} монет`}</button></div>
    <label class="clan-muted" for="garage-bolide">Болид</label>
    <select id="garage-bolide" class="modal-input">${profile.bolide.available_ids.map((id) => `<option value="${id}" ${id === profile.bolide.id ? 'selected' : ''}>${id.toUpperCase()}</option>`).join('')}</select>
    <div class="clan-config-row"><div><b>${escapeHtml(profile.pilot.name)} · ур. ${profile.pilot.level}</b><div class="clan-muted">Пилот · ${escapeHtml(profile.pilot.team ?? '')} · ${profile.pilot.xp.toLocaleString('ru-RU')} XP</div></div><button class="clan-mini-btn primary" data-garage-upgrade="pilot" ${profile.pilot.level >= profile.pilot.max_level ? 'disabled' : ''}>${profile.pilot.level >= profile.pilot.max_level ? 'Макс.' : `${profile.pilot.upgrade_cost.toLocaleString('ru-RU')} монет`}</button></div>
    <label class="clan-muted" for="garage-pilot">Пилот</label>
    <select id="garage-pilot" class="modal-input">${profile.pilot.available_ids.map((id) => `<option value="${id}" ${id === profile.pilot.id ? 'selected' : ''}>${id}</option>`).join('')}</select>
    <button class="clan-btn primary" id="garage-select">Выбрать состав</button>
    <div class="modal-actions"><button class="modal-action default" data-modal-close>Закрыть</button></div>
  `);
  bindModalClose(modal);
  modal.element.querySelectorAll<HTMLButtonElement>('[data-garage-upgrade]').forEach((button) => {
    button.addEventListener('click', async () => {
      const part = button.dataset.garageUpgrade;
      if (part !== 'bolide' && part !== 'pilot') return;
      button.disabled = true;
      try {
        const updated = await apiFetch<GarageProfile>('/api/garage/upgrade', {
          method: 'POST',
          body: JSON.stringify({ part }),
        });
        showToast(`${part === 'bolide' ? 'Болид' : 'Пилот'}: уровень ${updated[part].level}`, 'success');
        renderGarageModal(modal, updated, onUpdate);
        await onUpdate?.();
      } catch (error) {
        button.disabled = false;
        showToast(errorMessage(error), 'error');
      }
    });
  });
  modal.element.querySelector('#garage-select')?.addEventListener('click', async () => {
    const bolide = modal.element.querySelector<HTMLSelectElement>('#garage-bolide');
    const pilot = modal.element.querySelector<HTMLSelectElement>('#garage-pilot');
    try {
      await apiFetch('/api/garage/select', {
        method: 'POST',
        body: JSON.stringify({
          bolide_id: bolide?.value,
          pilot_id: pilot?.value,
        }),
      });
      modal.close();
      showToast('Состав выбран', 'success');
    } catch (error) {
      showToast(errorMessage(error), 'error');
    }
  });
}

function openCreateClanModal(onUpdate: () => Promise<void>): void {
  const modal = new Modal();
  modal.show(`
    <div class="modal-title">Создать клан</div>
    <input type="text" id="clan-name" class="modal-input" placeholder="Название (3-24)" />
    <input type="text" id="clan-tag" class="modal-input" placeholder="Тег (2-4 буквы)" />
    <div class="modal-actions"><button class="modal-action primary" id="clan-confirm">Создать</button><button class="modal-action default" data-modal-close>Отмена</button></div>
  `);
  bindModalClose(modal);
  document.getElementById('clan-confirm')?.addEventListener('click', async () => {
    const name = (document.getElementById('clan-name') as HTMLInputElement).value.trim();
    const tag = (document.getElementById('clan-tag') as HTMLInputElement).value.trim().toUpperCase();
    if (name.length < 3 || name.length > 24 || tag.length < 2 || tag.length > 4) {
      return showToast('Проверь название и тег', 'error');
    }
    try {
      await apiFetch('/api/clan/create', { method: 'POST', body: JSON.stringify({ name, tag }) });
      modal.close();
      showToast('Клан создан', 'success');
      await onUpdate();
    } catch (error) {
      showToast(errorMessage(error), 'error');
    }
  });
}

function fallbackBonuses(level: number): ClanBonuses {
  return {
    drop_bonus: level * 0.05,
    money_bonus: level * 0.05,
    auction_discount: level * 0.5,
    extra_attempts: Math.max(0, level - 3),
    max_members: 10 + Math.max(0, level - 1) * 5,
    level,
  };
}

function roleLabel(role: string | null): string {
  const labels: Record<string, string> = { leader: 'Лидер', officer: 'Офицер', member: 'Участник' };
  return labels[role ?? 'member'] ?? labels.member;
}

function bindModalClose(modal: Modal): void {
  modal.element.querySelectorAll<HTMLElement>('[data-modal-close]').forEach((button) => {
    button.addEventListener('click', () => modal.close());
  });
}

function errorMessage(error: unknown): string {
  return (error as { message?: string })?.message ?? 'Ошибка';
}

function escapeHtml(text: string): string {
  return String(text ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}
