"""Admin-only bot command for infrastructure diagnostics."""

from time import perf_counter

from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

from backend.bot.utils.decorators import require_admin
from backend.services.health import HealthReport, collect_health_report

router = Router()

HEALTH_CACHE_TTL = 10.0
_health_cache: tuple[float, str] | None = None


def _milliseconds(value: float | None) -> str:
    if value is None:
        return "—"
    return f"{value:.1f} ms"


def format_health_report(report: HealthReport) -> str:
    """Форматирует метрики в HTML-сообщение без технических секретов."""
    if report.database_ok:
        database = (
            f"💾 База: <b>ok</b> · connect {_milliseconds(report.database_connect_ms)}"
            f" · query {_milliseconds(report.database_query_ms)}"
        )
    else:
        database = f"💾 База: <b>error</b> · {_milliseconds(report.database_total_ms)}"

    if report.telegram_ok:
        telegram = (
            f"📡 Telegram API: <b>ok</b> · "
            f"{_milliseconds(report.telegram_latency_ms)}"
        )
        status = "active" if report.webhook_active else "not configured"
        pending = (
            f" · pending {report.webhook_pending}"
            if report.webhook_pending is not None
            else ""
        )
        error = " · last error" if report.webhook_has_error else ""
        webhook = f"🔗 Webhook: <b>{status}</b>{pending}{error}"
    else:
        telegram = (
            "📡 Telegram API: <b>error</b> · "
            f"{_milliseconds(report.telegram_latency_ms)}"
        )
        webhook = "🔗 Webhook: <b>unknown</b>"

    return "\n".join(
        [
            "🩺 <b>Health</b>",
            database,
            telegram,
            webhook,
            f"⚙️ Сервер: event loop {_milliseconds(report.event_loop_ms)}",
        ]
    )


@router.message(Command("health"))
@require_admin
async def cmd_health(message: Message) -> None:
    """Показывает admin диагностику инфраструктуры бота."""
    global _health_cache
    now = perf_counter()
    if _health_cache is not None:
        cached_at, cached_text = _health_cache
        if now - cached_at < HEALTH_CACHE_TTL:
            await message.answer(cached_text, parse_mode="HTML")
            return

    report = await collect_health_report(message.bot)
    text = format_health_report(report)
    _health_cache = (perf_counter(), text)
    await message.answer(text, parse_mode="HTML")
