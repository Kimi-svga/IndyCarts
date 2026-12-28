/**
 * Команда system — системные команды.
 */

import { apiFetch } from '@/api/client';
import { runAdminCommand } from '@/api/repo';
import type { Command, CommandContext } from '@/types/command';
import { Result } from '@/types/result';

interface SystemStats {
  players: number;
  newToday: number;
  active7d: number;
  coinsInGame: number;
  cardsInPlay: number;
  plusActive: number;
}

interface HealthResponse {
  status: string;
  api: string;
  service: string;
  version: string;
  database: {
    status: string;
    latency_ms: number;
  };
}

export const systemCommand: Command = {
  name: 'system',
  description: 'Системные команды',
  usage: 'system <action>',
  examples: ['system stats', 'system health', 'system whoami', 'system date'],

  async run(ctx: CommandContext) {
    const action = ctx.args[0] ?? 'stats';

    switch (action) {
      case 'stats': {
        try {
          const stats = await runAdminCommand('system.stats', [], {}) as SystemStats;
          return Result.kv([
            ['Игроков', formatNumber(stats.players), 'blue'],
            ['Новых за день', formatNumber(stats.newToday), 'green'],
            ['Активных (7д)', formatNumber(stats.active7d)],
            ['Монет в игре', formatNumber(stats.coinsInGame), 'gold'],
            ['Карт в игре', formatNumber(stats.cardsInPlay)],
            ['Indy+ активных', formatNumber(stats.plusActive), 'gold'],
          ]);
        } catch (error) {
          return Result.error(escapeHtml(errorMessage(error)));
        }
      }

      case 'health': {
        const started = performance.now();
        try {
          const health = await apiFetch<HealthResponse>('/api/health');
          const apiLatency = Math.round(performance.now() - started);
          return Result.kv([
            ['API', escapeHtml(`${health.status} (${apiLatency} ms)`)],
            ['Database', escapeHtml(`${health.database.status} (${health.database.latency_ms} ms)`)],
            ['Service', escapeHtml(health.service)],
            ['Version', escapeHtml(health.version)],
          ]);
        } catch (error) {
          return Result.error(escapeHtml(errorMessage(error)));
        }
      }

      case 'whoami':
        return Result.kv([
          ['Telegram ID', String(ctx.user.telegramId)],
          ['Username', escapeHtml(`@${ctx.user.username}`), 'green'],
          ['Роль', escapeHtml(ctx.user.role), 'blue'],
        ]);

      case 'date': {
        const now = new Date();
        const date = now.toLocaleDateString('ru-RU');
        const time = now.toLocaleTimeString('ru-RU');
        return Result.kv([
          ['Дата', date],
          ['Время', time, 'blue'],
          ['UTC', now.toISOString()],
        ]);
      }

      default:
        return Result.error(`неизвестное действие: ${escapeHtml(action)}`);
    }
  },
};

function formatNumber(value: number): string {
  return value.toLocaleString('ru-RU');
}

function errorMessage(error: unknown): string {
  return (error as { message?: string })?.message ?? 'Ошибка API';
}

function escapeHtml(text: string): string {
  return text
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}
