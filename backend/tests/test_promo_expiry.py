from datetime import datetime, timedelta

import pytest
from sqlalchemy import create_engine, event, inspect, select, text

from backend.db.models import PromoActivation, PromoCode, User
from backend.db.session import _ensure_promo_expires_column
from backend.services.promo import (
    PromoError,
    activate_promo,
    build_new_year_promo_text,
    parse_promo_expiry,
)


def test_parse_promo_expiry_uses_msk():
    assert parse_promo_expiry("01.01.2027 00:30") == datetime(2026, 12, 31, 21, 30)
    assert parse_promo_expiry("01.01.2027") == datetime(2026, 12, 31, 21, 0)
    assert parse_promo_expiry("0") is None


def test_parse_promo_expiry_supports_durations_and_rejects_invalid_input():
    now = datetime(2026, 12, 31, 21, 0)
    assert parse_promo_expiry("24ч", now) == now + timedelta(hours=24)
    assert parse_promo_expiry("7д", now) == now + timedelta(days=7)

    with pytest.raises(ValueError):
        parse_promo_expiry("next year")


def test_new_year_push_text_contains_escaped_code_and_msk_expiry():
    text = build_new_year_promo_text(
        "NEW<YEAR",
        100,
        2,
        None,
        datetime(2026, 12, 31, 21, 30),
    )

    assert "NEW&lt;YEAR" in text
    assert "01.01.2027 00:30 МСК" in text
    assert "💰 +100 монет" in text


@pytest.mark.asyncio
async def test_activate_promo_applies_rewards(test_db):
    def assign_activation_id(mapper, connection, target):
        target.id = 1

    event.listen(PromoActivation, "before_insert", assign_activation_id)
    try:
        async with test_db() as session:
            user = User(
                id=1,
                telegram_id=123,
                username="promo_user",
                username_normalized="promo_user",
                balance=100,
                daily_attempts=1,
            )
            promo = PromoCode(
                id=1,
                code="NEWYEAR",
                reward_money=50,
                reward_attempts=2,
                is_active=True,
                activations=0,
                expires_at=datetime.utcnow() + timedelta(days=1),
            )
            session.add_all([user, promo])
            await session.commit()

            result = await activate_promo(session, 123, "NEWYEAR")

            assert result == {"money": 50, "attempts": 2, "card_name": None}
            assert user.balance == 150
            assert user.daily_attempts == 3
            assert promo.activations == 1
            activation = (await session.execute(
                select(PromoActivation).where(
                    PromoActivation.promo_id == promo.id,
                    PromoActivation.user_id == user.id,
                )
            )).scalar_one_or_none()
            assert activation is not None
    finally:
        event.remove(PromoActivation, "before_insert", assign_activation_id)


@pytest.mark.asyncio
async def test_expired_promo_does_not_change_user(test_db):
    async with test_db() as session:
        user = User(
            id=1,
            telegram_id=123,
            username="promo_user",
            username_normalized="promo_user",
            balance=100,
            daily_attempts=1,
        )
        promo = PromoCode(
            id=1,
            code="OLDYEAR",
            reward_money=50,
            reward_attempts=2,
            is_active=True,
            activations=0,
            expires_at=datetime.utcnow() - timedelta(minutes=1),
        )
        session.add_all([user, promo])
        await session.commit()

        with pytest.raises(PromoError, match="истёк"):
            await activate_promo(session, 123, "OLDYEAR")

        assert user.balance == 100
        assert user.daily_attempts == 1
        assert promo.activations == 0
        activation = (await session.execute(
            select(PromoActivation).where(PromoActivation.promo_id == promo.id)
        )).scalar_one_or_none()
        assert activation is None


def test_promo_expiry_migration_adds_column_to_existing_table():
    engine = create_engine("sqlite:///:memory:")
    try:
        with engine.begin() as connection:
            connection.execute(text(
                "CREATE TABLE promocodes (id INTEGER PRIMARY KEY, code VARCHAR(32))"
            ))
            _ensure_promo_expires_column(connection)
            columns = {column["name"] for column in inspect(connection).get_columns("promocodes")}
        assert "expires_at" in columns
    finally:
        engine.dispose()


@pytest.mark.asyncio
async def test_new_year_push_sends_to_users_with_activation_button():
    from types import SimpleNamespace

    from backend.bot.handlers.admin import send_new_year_promo_push

    class FakeBot:
        def __init__(self):
            self.calls = []

        async def send_message(self, user_id, text, **kwargs):
            if user_id == 2:
                raise RuntimeError("blocked")
            self.calls.append((user_id, text, kwargs))

    bot = FakeBot()
    message = SimpleNamespace(bot=bot)

    sent = await send_new_year_promo_push(message, "🎄 NEWYEAR", [1, 2, 3])

    assert sent == 2
    assert [call[0] for call in bot.calls] == [1, 3]
    assert all(call[2]["reply_markup"] is not None for call in bot.calls)
