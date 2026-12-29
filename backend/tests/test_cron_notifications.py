from datetime import datetime, timedelta

import pytest
from sqlalchemy import select

from backend.db.models import CronNotificationLog, DailyReward, User
from backend.indycarts.tasks import notifications

NOW = datetime(2026, 1, 10, 12, 0)


class FakeBot:
    def __init__(self):
        self.messages = []
        self.reply_markups = []
        self.fail = False

    async def send_message(self, telegram_id, text, parse_mode=None, reply_markup=None):
        if self.fail:
            raise RuntimeError("test send failure")
        self.messages.append((telegram_id, text, parse_mode))
        self.reply_markups.append(reply_markup)


async def add_user(session, telegram_id, **kwargs):
    values = {
        "id": telegram_id,
        "telegram_id": telegram_id,
        "username": f"user{telegram_id}",
        "username_normalized": f"user{telegram_id}",
        "first_name": "Test",
        "last_seen_at": NOW,
        "is_banned": False,
    }
    values.update(kwargs)
    user = User(**values)
    session.add(user)
    await session.flush()
    return user


def configure(monkeypatch, test_db):
    fake_bot = FakeBot()
    monkeypatch.setattr(notifications, "AsyncSessionLocal", test_db)
    monkeypatch.setattr(notifications, "bot", fake_bot)
    return fake_bot


@pytest.mark.asyncio
async def test_daily_reward_notifications_are_filtered_and_deduplicated(test_db, monkeypatch):
    fake_bot = configure(monkeypatch, test_db)
    async with test_db() as session:
        await add_user(session, 101)
        claimed = await add_user(session, 102)
        previous_day = await add_user(session, 103)
        session.add(DailyReward(
            id=1001,
            user_id=claimed.id,
            reward_date=NOW.date(),
            money=450,
            attempts=2,
        ))
        session.add(DailyReward(
            id=1002,
            user_id=previous_day.id,
            reward_date=NOW.date() - timedelta(days=1),
            money=450,
            attempts=2,
        ))
        await session.commit()

    assert await notifications.send_daily_reward_notifications(NOW) == 2
    assert {message[0] for message in fake_bot.messages} == {101, 103}
    assert (
        fake_bot.reply_markups[0].inline_keyboard[0][0].text
        == "🎁 Забрать ежедневку"
    )
    assert await notifications.send_daily_reward_notifications(NOW) == 0
    assert len(fake_bot.messages) == 2

    async with test_db() as session:
        logs = (await session.execute(
            select(CronNotificationLog)
        )).scalars().all()
        assert len(logs) == 2


@pytest.mark.asyncio
async def test_plus_case_notifications_require_active_subscription(test_db, monkeypatch):
    fake_bot = configure(monkeypatch, test_db)
    async with test_db() as session:
        await add_user(
            session,
            201,
            plus_tier="indy_plus",
            plus_expires_at=NOW + timedelta(days=1),
        )
        await add_user(
            session,
            202,
            plus_tier="indy_plus",
            plus_expires_at=NOW + timedelta(days=1),
            last_plus_case_at=NOW,
        )
        await add_user(
            session,
            203,
            plus_tier="indy_plus",
            plus_expires_at=NOW - timedelta(days=1),
        )
        await add_user(
            session,
            204,
            plus_tier="free",
            plus_expires_at=NOW + timedelta(days=1),
        )
        await add_user(
            session,
            205,
            plus_tier="indy_plus",
            plus_expires_at=NOW + timedelta(days=1),
            last_plus_case_at=NOW - timedelta(days=1),
        )
        await session.commit()

    assert await notifications.send_plus_daily_case_notifications(NOW) == 2
    assert {message[0] for message in fake_bot.messages} == {201, 205}
    assert fake_bot.reply_markups[0].inline_keyboard[0][0].callback_data == "plus_daily_case"
    assert await notifications.send_plus_daily_case_notifications(NOW) == 0


@pytest.mark.asyncio
async def test_inactivity_notification_repeats_only_after_a_new_visit(test_db, monkeypatch):
    fake_bot = configure(monkeypatch, test_db)
    async with test_db() as session:
        old_user = await add_user(
            session,
            301,
            last_seen_at=NOW - timedelta(days=3),
        )
        old_user_id = old_user.id
        recent_user = await add_user(
            session,
            302,
            last_seen_at=NOW - timedelta(days=1),
        )
        recent_user_id = recent_user.id
        await add_user(
            session,
            303,
            last_seen_at=NOW - timedelta(days=4),
            is_banned=True,
        )
        await session.commit()

    assert await notifications.send_inactivity_notifications(NOW) == 1
    assert [message[0] for message in fake_bot.messages] == [301]
    assert await notifications.send_inactivity_notifications(NOW) == 0

    async with test_db() as session:
        user = await session.get(User, old_user_id)
        user.last_seen_at = NOW
        recent_user = await session.get(User, recent_user_id)
        recent_user.last_seen_at = NOW + timedelta(days=10)
        await session.commit()

    later = NOW + timedelta(days=4)
    assert await notifications.send_inactivity_notifications(later) == 1
    assert len(fake_bot.messages) == 2


@pytest.mark.asyncio
async def test_failed_telegram_send_can_be_retried(test_db, monkeypatch):
    fake_bot = configure(monkeypatch, test_db)
    fake_bot.fail = True
    async with test_db() as session:
        await add_user(session, 401)
        await session.commit()

    assert await notifications.send_daily_reward_notifications(NOW) == 0
    async with test_db() as session:
        assert (await session.execute(
            select(CronNotificationLog)
        )).scalars().all() == []

    fake_bot.fail = False
    assert await notifications.send_daily_reward_notifications(NOW) == 1
    assert len(fake_bot.messages) == 1
