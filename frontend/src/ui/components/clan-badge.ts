export const CLAN_BADGES = ['shield', 'flame', 'swords', 'crosshair', 'skull', 'star', 'crown', 'zap'] as const;

export const CLAN_BADGE_LABELS: Record<string, string> = {
  shield: 'Щит',
  flame: 'Пламя',
  swords: 'Мечи',
  crosshair: 'Прицел',
  skull: 'Череп',
  star: 'Звезда',
  crown: 'Корона',
  zap: 'Молния',
};

export function clanBadgeIcon(badge: string, size = 28): string {
  const safeBadge = CLAN_BADGES.find((item) => item === badge) ?? 'shield';
  return `<iconify-icon icon="lucide:${safeBadge}" width="${size}" height="${size}" aria-hidden="true"></iconify-icon>`;
}
