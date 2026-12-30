import os
from datetime import datetime, timedelta
from types import SimpleNamespace

import pytest
from aiogram.types import CallbackQuery
os.environ.setdefault("BOT_TOKEN", "123456789:ABCDEFGHIJKLMNOPQRSTUVWXYZABCDEFGHI")
os.environ.setdefault("WEBHOOK_SECRET", "test-secret")
os.environ.setdefault("DATABASE_URL", "postgresql+asyncpg://user:password@localhost:5432/test")

from backend.bot.handlers import menu as menu_module
from backend.bot.keyboards.main import MainMenu, get_main_menu
from backend.bot.middlewares import last_seen as last_seen_module
from backend.bot.middlewares.callback import CallbackAnswerMiddleware
from backend.bot.middlewares.last_seen import LastSeenMiddleware
from backend.bot.utils.main_menu import build_main_menu_text
from backend.bot.utils.stable import safe_answer
from backend.db.models import Badge, Card, Clan, ClanMember, Friend, User, UserBadge, UserCard


def _callback_query() -> CallbackQuery:
    return CallbackQuery.model_validate(
        {
            "id": "callback-1",
            "from": {"id": 123, "is_bot": False, "first_name": "Test"},
            "chat_instance": "chat-instance",
            "data": "noop",
        }
    )


@pytest.fixture
def callback_answers(monkeypatch: pytest.MonkeyPatch) -> list[tuple[str, str | None, bool]]:
    answers: list[tuple[str, str | None, bool]] = []

    async def answer(
        self: CallbackQuery,
        text: str | None = None,
        show_alert: bool = False,
        **kwargs,
    ) -> bool:
        answers.append((self.id, text, show_alert))
        return True

    monkeypatch.setattr(CallbackQuery, "answer", answer)
    return answers


@pytest.mark.asyncio
async def test_callback_middleware_does_not_duplicate_explicit_answer(
    callback_answers: list[tuple[str, str | None, bool]],
) -> None:
    query = _callback_query()

    async def handler(event: CallbackQuery, data: dict) -> None:
        await safe_answer(event)
        await safe_answer(event, "duplicate", show_alert=True)

    await CallbackAnswerMiddleware()(handler, query, {})

    assert callback_answers == [("callback-1", None, False)]


@pytest.mark.asyncio
async def test_callback_middleware_answers_unhandled_callback_once(
    callback_answers: list[tuple[str, str | None, bool]],
) -> None:
    async def handler(event: CallbackQuery, data: dict) -> None:
        return None

    await CallbackAnswerMiddleware()(handler, _callback_query(), {})

    assert callback_answers == [("callback-1", None, False)]


@pytest.mark.asyncio
async def test_back_to_menu_reuses_loaded_main_user(monkeypatch: pytest.MonkeyPatch) -> None:
    query = SimpleNamespace()
    main_user = SimpleNamespace(id=1)
    received_users = []

    async def answer(target) -> None:
        return None

    async def show_menu(target, user=None) -> None:
        received_users.append(user)

    monkeypatch.setattr(menu_module, "safe_answer", answer)
    monkeypatch.setattr(menu_module, "show_main_menu", show_menu)

    await menu_module.cb_back(query, main_user=main_user)

    assert received_users == [main_user]


@pytest.mark.asyncio
async def test_last_seen_skips_recent_update(test_db, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(last_seen_module, "AsyncSessionLocal", test_db)
    previous = datetime.utcnow() - timedelta(minutes=1)
    async with test_db() as session:
        user = User(
            id=1,
            telegram_id=123,
            username="testuser",
            username_normalized="testuser",
            last_seen_at=previous,
        )
        session.add(user)
        await session.commit()

    async def handler(event, data) -> str:
        return "handled"

    result = await LastSeenMiddleware()(handler, SimpleNamespace(), {"main_user": user})

    assert result == "handled"
    assert user.last_seen_at == previous
    async with test_db() as session:
        db_user = await session.get(User, user.id)
        assert db_user.last_seen_at == previous


@pytest.mark.asyncio
async def test_last_seen_updates_stale_user(test_db, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(last_seen_module, "AsyncSessionLocal", test_db)
    stale = datetime.utcnow() - timedelta(minutes=10)
    async with test_db() as session:
        user = User(
            id=1,
            telegram_id=123,
            username="testuser",
            username_normalized="testuser",
            last_seen_at=stale,
        )
        session.add(user)
        await session.commit()

    async def handler(event, data) -> None:
        return None

    await LastSeenMiddleware()(handler, SimpleNamespace(), {"main_user": user})

    assert user.last_seen_at > stale
    async with test_db() as session:
        db_user = await session.get(User, user.id)
        assert db_user.last_seen_at == user.last_seen_at


@pytest.mark.asyncio
async def test_main_menu_uses_one_query_and_preserves_stats(
    test_db,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async with test_db() as session:
        user = User(
            id=1,
            telegram_id=123,
            username="testuser",
            username_normalized="testuser",
            balance=1000,
            daily_attempts=2,
            pvp_rating=1000,
            daily_streak=3,
        )
        other_user = User(
            id=2,
            telegram_id=456,
            username="other",
            username_normalized="other",
        )
        card = Card(
            id=1,
            name="Card",
            rarity="basic",
            base_price=100,
            current_price=150,
            floor_price=100,
            ceiling_price=200,
        )
        badge = Badge(
            id=1,
            code="speed",
            name="Speed",
            icon="⚡",
            description="Speed badge",
        )
        second_badge = Badge(
            id=2,
            code="racer",
            name="Racer",
            icon="🔥",
            description="Racer badge",
        )
        clan = Clan(
            id=1,
            name="Test clan",
            tag="TEST",
            owner_id=user.id,
            level=2,
        )
        session.add_all([user, other_user, card, badge, second_badge, clan])
        await session.flush()
        session.add_all(
            [
                UserCard(id=1, user_id=user.id, card_id=card.id),
                ClanMember(id=1, clan_id=clan.id, user_id=user.id, role="owner"),
                Friend(id=1, user_id=user.id, friend_id=other_user.id),
                UserBadge(id=1, user_id=user.id, badge_id=badge.id),
                UserBadge(id=2, user_id=user.id, badge_id=second_badge.id),
            ]
        )
        await session.commit()

        execute_calls = 0
        original_execute = session.execute

        async def counted_execute(*args, **kwargs):
            nonlocal execute_calls
            execute_calls += 1
            return await original_execute(*args, **kwargs)

        monkeypatch.setattr(session, "execute", counted_execute)
        text = await build_main_menu_text(user, session)

    assert execute_calls == 1
    assert "❄️🎄" in text
    assert "С Новым годом" in text
    assert "⚡🔥" in text
    assert "🃏 <b>1</b> карт" in text
    assert "💎 <b>150</b>" in text
    assert "👥 Друзей: <b>1</b>" in text
    assert "🏰 [TEST]" in text
    assert "ур.2" in text


@pytest.mark.asyncio
async def test_main_menu_without_badges(test_db) -> None:
    async with test_db() as session:
        user = User(
            id=1,
            telegram_id=123,
            username="testuser",
            username_normalized="testuser",
        )
        session.add(user)
        await session.commit()

        text = await build_main_menu_text(user, session)

    assert "@testuser" in text
    assert "🃏 <b>0</b> карт" in text


def test_main_menu_new_year_button_keeps_callback_data() -> None:
    markup = get_main_menu()
    buttons = [button for row in markup.inline_keyboard for button in row]
    daily_button = next(
        button
        for button in buttons
        if button.callback_data == MainMenu(action="daily").pack()
    )

    assert daily_button.text == "🎁 Ежедневка"
    assert all(button.callback_data for button in buttons)
