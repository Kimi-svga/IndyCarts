import os
import re
from pathlib import Path
from types import SimpleNamespace

import pytest

os.environ.setdefault("BOT_TOKEN", "123456789:ABCDEFGHIJKLMNOPQRSTUVWXYZABCDEFGHI")
os.environ.setdefault("WEBHOOK_SECRET", "test-secret")
os.environ.setdefault("DATABASE_URL", "postgresql+asyncpg://user:password@localhost:5432/test")
os.environ.setdefault("RENDER_EXTERNAL_URL", "https://example.onrender.com")

from backend.bot.handlers import help as help_module
from backend.bot.handlers import roles as roles_module
from backend.bot.handlers import stats as stats_module
from backend.core.version import APP_VERSION


HANDLERS_DIR = Path(__file__).resolve().parents[1] / "bot" / "handlers"


def _registered_commands() -> set[str]:
    commands = {"start"}
    for path in HANDLERS_DIR.glob("*.py"):
        commands.update(re.findall(r'Command\("([a-z_]+)"\)', path.read_text(encoding="utf-8")))
    return commands


def _documented_commands() -> set[str]:
    text = "\n".join(
        section
        for _, section in help_module.ROLE_SECTIONS
    ) + help_module.PLAYER_COMMANDS
    return set(re.findall(r"(?<!<)/([a-z_]+)", text))


def test_help_covers_every_registered_command_without_stale_entries() -> None:
    assert _documented_commands() == _registered_commands()


@pytest.mark.asyncio
async def test_help_respects_role_sections(monkeypatch: pytest.MonkeyPatch) -> None:
    async def role(player_role: str | None):
        async def get_role(_telegram_id: int) -> str | None:
            return player_role

        return get_role

    monkeypatch.setattr(help_module, "get_user_role", await role(None))
    player_help = await help_module._build_help(1)
    assert "/warn" not in player_help
    assert "/stats —" not in player_help
    assert "/giveaway" not in player_help

    monkeypatch.setattr(help_module, "get_user_role", await role("moderator"))
    moderator_help = await help_module._build_help(1)
    assert "/warn" in moderator_help
    assert "/support_panel" in moderator_help
    assert "/stats —" not in moderator_help
    assert "/giveaway" not in moderator_help

    monkeypatch.setattr(help_module, "get_user_role", await role("owner"))
    owner_help = await help_module._build_help(1)
    assert "/stats —" in owner_help
    assert "/giveaway" in owner_help
    assert "/winter_add" in owner_help


def test_help_messages_stay_within_telegram_limit() -> None:
    text = "\n".join(f"line {index}" for index in range(500))
    chunks = help_module._split_help(text)

    assert len(chunks) > 1
    assert all(len(chunk) <= 3500 for chunk in chunks)
    assert "\n".join(chunks) == text


def test_stats_and_api_use_the_same_current_version() -> None:
    from backend.indycarts import web

    assert re.fullmatch(r"\d+\.\d+\.\d+", APP_VERSION)
    assert stats_module.APP_VERSION == APP_VERSION
    assert web.app.version == APP_VERSION


@pytest.mark.asyncio
async def test_adminrole_requires_moderator(monkeypatch: pytest.MonkeyPatch) -> None:
    answers: list[str] = []

    async def answer(text: str) -> None:
        answers.append(text)

    async def deny(_telegram_id: int, _required: str) -> bool:
        return False

    monkeypatch.setattr(roles_module, "check_role", deny)
    message = SimpleNamespace(
        from_user=SimpleNamespace(id=1),
        text="/adminrole @user",
        answer=answer,
    )

    await roles_module.cmd_adminrole(message)
    assert answers == ["⛔ Нет доступа"]
