import os
from types import SimpleNamespace

import pytest

os.environ.setdefault("BOT_TOKEN", "123456789:ABCDEFGHIJKLMNOPQRSTUVWXYZABCDEFGHI")
os.environ.setdefault("WEBHOOK_SECRET", "test-secret")
os.environ.setdefault("DATABASE_URL", "postgresql+asyncpg://user:password@localhost:5432/test")

from backend.bot.handlers import health as health_module
from backend.bot.utils import decorators as decorators_module
from backend.services import health as health_service
from backend.services.health import HealthReport


def _webhook_info(**overrides):
    values = {
        "url": "https://example.com/webhook",
        "pending_update_count": 0,
        "last_error_date": None,
        "last_error_message": None,
    }
    values.update(overrides)
    return SimpleNamespace(**values)


class FakeBot:
    def __init__(self, info=None, error=None):
        self.info = info or _webhook_info()
        self.error = error

    async def get_webhook_info(self):
        if self.error:
            raise self.error
        return self.info


def _report(**overrides) -> HealthReport:
    values = {
        "database_ok": True,
        "database_connect_ms": 1.0,
        "database_query_ms": 2.0,
        "database_total_ms": 3.0,
        "telegram_ok": True,
        "telegram_latency_ms": 4.0,
        "webhook_active": True,
        "webhook_pending": 0,
        "webhook_has_error": False,
        "event_loop_ms": 0.5,
    }
    values.update(overrides)
    return HealthReport(**values)


@pytest.mark.asyncio
async def test_collect_health_report_checks_database_and_telegram(
    test_db,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(health_service, "AsyncSessionLocal", test_db)
    bot = FakeBot(_webhook_info(pending_update_count=3))

    report = await health_service.collect_health_report(bot)

    assert report.database_ok is True
    assert report.database_connect_ms is not None
    assert report.database_query_ms is not None
    assert report.telegram_ok is True
    assert report.webhook_active is True
    assert report.webhook_pending == 3
    assert report.webhook_has_error is False
    assert report.telegram_latency_ms >= 0
    assert report.event_loop_ms >= 0


@pytest.mark.asyncio
async def test_collect_health_report_handles_database_and_telegram_errors(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class BrokenSession:
        async def __aenter__(self):
            raise RuntimeError("database unavailable")

        async def __aexit__(self, *args):
            return None

    monkeypatch.setattr(health_service, "AsyncSessionLocal", lambda: BrokenSession())
    bot = FakeBot(error=RuntimeError("telegram unavailable"))

    report = await health_service.collect_health_report(bot)

    assert report.database_ok is False
    assert report.database_connect_ms is None
    assert report.database_query_ms is None
    assert report.telegram_ok is False
    assert report.webhook_pending is None
    assert report.database_total_ms >= 0
    assert report.telegram_latency_ms >= 0


def test_format_health_report_hides_technical_details() -> None:
    report = _report(webhook_pending=4, webhook_has_error=True)

    text = health_module.format_health_report(report)

    assert "База" in text
    assert "Telegram API" in text
    assert "pending 4" in text
    assert "last error" in text
    assert "https://" not in text
    assert "example.com" not in text


def test_format_health_report_shows_errors() -> None:
    report = _report(
        database_ok=False,
        telegram_ok=False,
        webhook_active=False,
        webhook_pending=None,
    )

    text = health_module.format_health_report(report)

    assert "База: <b>error</b>" in text
    assert "Telegram API: <b>error</b>" in text
    assert "Webhook: <b>unknown</b>" in text


@pytest.mark.asyncio
async def test_health_command_denies_non_admin(monkeypatch: pytest.MonkeyPatch) -> None:
    async def deny(_telegram_id: int, _required: str) -> bool:
        return False

    monkeypatch.setattr(decorators_module, "check_role", deny)
    answers = []

    async def answer(text: str, **kwargs) -> None:
        answers.append(text)

    message = SimpleNamespace(
        from_user=SimpleNamespace(id=1),
        answer=answer,
    )

    await health_module.cmd_health(message)

    assert answers == ["⛔ Нет доступа"]


@pytest.mark.asyncio
async def test_health_command_allows_admin_and_uses_cache(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def allow(_telegram_id: int, _required: str) -> bool:
        return True

    monkeypatch.setattr(decorators_module, "check_role", allow)
    monkeypatch.setattr(health_module, "_health_cache", None)
    calls = 0

    async def fake_collect(_bot):
        nonlocal calls
        calls += 1
        return _report()

    monkeypatch.setattr(health_module, "collect_health_report", fake_collect)
    answers = []

    async def answer(text: str, **kwargs) -> None:
        answers.append(text)

    message = SimpleNamespace(
        from_user=SimpleNamespace(id=1),
        bot=FakeBot(),
        answer=answer,
    )

    await health_module.cmd_health(message)
    await health_module.cmd_health(message)

    assert calls == 1
    assert len(answers) == 2
    assert all("Health" in text for text in answers)
