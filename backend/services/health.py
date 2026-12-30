"""Диагностика инфраструктуры для bot-команды /health."""

import asyncio
from dataclasses import dataclass
from time import perf_counter

from aiogram import Bot
from sqlalchemy import text

from backend.db.session import AsyncSessionLocal


@dataclass(frozen=True)
class HealthReport:
    """Результат проверки базы, Telegram API и event loop."""

    database_ok: bool
    database_connect_ms: float | None
    database_query_ms: float | None
    database_total_ms: float
    telegram_ok: bool
    telegram_latency_ms: float
    webhook_active: bool
    webhook_pending: int | None
    webhook_has_error: bool
    event_loop_ms: float


async def _check_database() -> tuple[bool, float | None, float | None, float]:
    started = perf_counter()
    connect_ms = None
    query_ms = None
    try:
        async with AsyncSessionLocal() as session:
            connection_started = perf_counter()
            await session.connection()
            connect_ms = (perf_counter() - connection_started) * 1000
            query_started = perf_counter()
            await session.execute(text("SELECT 1"))
            query_ms = (perf_counter() - query_started) * 1000
    except Exception:
        return False, connect_ms, query_ms, (perf_counter() - started) * 1000
    return True, connect_ms, query_ms, (perf_counter() - started) * 1000


async def _check_telegram(
    bot: Bot,
) -> tuple[bool, float, bool, int | None, bool]:
    started = perf_counter()
    try:
        info = await bot.get_webhook_info()
    except Exception:
        return False, (perf_counter() - started) * 1000, False, None, False
    return (
        True,
        (perf_counter() - started) * 1000,
        bool(info.url),
        info.pending_update_count,
        bool(info.last_error_message or info.last_error_date),
    )


async def _measure_event_loop() -> float:
    started = perf_counter()
    await asyncio.sleep(0)
    return (perf_counter() - started) * 1000


async def collect_health_report(bot: Bot) -> HealthReport:
    """Проверяет зависимости бота параллельно и возвращает метрики."""
    database, telegram, event_loop_ms = await asyncio.gather(
        _check_database(),
        _check_telegram(bot),
        _measure_event_loop(),
    )
    database_ok, connect_ms, query_ms, database_total_ms = database
    (
        telegram_ok,
        telegram_latency_ms,
        webhook_active,
        webhook_pending,
        webhook_has_error,
    ) = telegram
    return HealthReport(
        database_ok=database_ok,
        database_connect_ms=connect_ms,
        database_query_ms=query_ms,
        database_total_ms=database_total_ms,
        telegram_ok=telegram_ok,
        telegram_latency_ms=telegram_latency_ms,
        webhook_active=webhook_active,
        webhook_pending=webhook_pending,
        webhook_has_error=webhook_has_error,
        event_loop_ms=event_loop_ms,
    )
