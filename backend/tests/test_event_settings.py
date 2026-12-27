import pytest
from fastapi import HTTPException

from backend.core.config import settings
from backend.api import market as market_api
from backend.api import plus as plus_api
from backend.api import shop as shop_api
from backend.db.models import Card, User
from backend.bot.keyboards.admin import get_admin_menu, get_events_menu
from backend.services.events import (
    apply_discount,
    get_event_settings,
    get_market_price,
    get_shop_attempt_cost,
    get_shop_attempts_limit,
    update_event_settings,
)
from backend.services.plus import get_plus_plan


def test_event_discounts_and_plus_plan_prices():
    assert apply_discount(200, 25) == 150
    assert apply_discount(200, 100) == 0
    assert apply_discount(20, 100, minimum=1) == 1

    monthly = get_plus_plan(False, 50)
    annual = get_plus_plan(True, 50)
    assert monthly.price_stars == max(1, settings.PLUS_PRICE_STARS // 2)
    assert monthly.price_coins == settings.PLUS_PRICE_COINS // 2
    assert annual.price_stars == max(1, settings.PLUS_ANNUAL_PRICE_STARS // 2)
    assert annual.price_coins == settings.PLUS_ANNUAL_PRICE_COINS // 2

    base_plan = get_plus_plan()
    assert base_plan.price_stars == settings.PLUS_PRICE_STARS
    assert base_plan.price_coins == settings.PLUS_PRICE_COINS


@pytest.mark.asyncio
async def test_event_settings_persist_and_expand_shop_limit(test_db):
    async with test_db() as session:
        defaults = await get_event_settings(session)
        assert defaults.shop_discount_percent == 0
        assert get_shop_attempts_limit(defaults) == settings.MAX_ATTEMPTS_PER_DAY

        expanded_limit = settings.MAX_ATTEMPTS_PER_DAY + 5
        event = await update_event_settings(
            session,
            shop_discount_percent=25,
            market_discount_percent=50,
            plus_discount_percent=10,
            shop_attempts_limit=expanded_limit,
        )

        assert event.shop_discount_percent == 25
        assert get_shop_attempts_limit(event) == expanded_limit
        assert get_shop_attempt_cost(2, event) == int(
            settings.SHOP_COIN_PER_ATTEMPT * 2 * 0.75
        )
        assert get_market_price(1000, event) == 500

    async with test_db() as session:
        saved = await get_event_settings(session)
        assert saved.market_discount_percent == 50
        assert saved.plus_discount_percent == 10
        assert saved.shop_attempts_limit == expanded_limit


@pytest.mark.asyncio
async def test_event_settings_reject_invalid_values(test_db):
    async with test_db() as session:
        with pytest.raises(ValueError):
            await update_event_settings(session, shop_discount_percent=101)
        with pytest.raises(ValueError):
            await update_event_settings(
                session,
                shop_attempts_limit=settings.MAX_ATTEMPTS_PER_DAY - 1,
            )


@pytest.mark.asyncio
async def test_api_responses_use_event_prices_and_limit(test_db, monkeypatch):
    monkeypatch.setattr(shop_api, "AsyncSessionLocal", test_db)
    monkeypatch.setattr(plus_api, "AsyncSessionLocal", test_db)
    monkeypatch.setattr(market_api, "AsyncSessionLocal", test_db)

    async with test_db() as session:
        await update_event_settings(
            session,
            shop_discount_percent=25,
            market_discount_percent=50,
            plus_discount_percent=50,
            shop_attempts_limit=settings.MAX_ATTEMPTS_PER_DAY + 5,
        )
        user = User(
            id=1,
            telegram_id=1001,
            username="eventuser",
            username_normalized="eventuser",
            balance=1_000_000,
            shop_attempts_today=0,
            plus_tier="free",
        )
        card = Card(
            id=1,
            name="Event card",
            rarity="basic",
            base_price=1000,
            current_price=1000,
            floor_price=300,
            ceiling_price=5000,
            is_active=True,
            is_sellable=True,
        )
        session.add(user)
        session.add(card)
        await session.commit()

    shop_result = await shop_api.shop_info(user)
    assert shop_result["max_attempts_per_day"] == settings.MAX_ATTEMPTS_PER_DAY + 5
    assert shop_result["attempt_packages"][0] == {"amount": 2, "cost": 75}
    assert shop_result["plus_price_coins"] == settings.PLUS_PRICE_COINS // 2

    plus_result = await plus_api.plus_info(user)
    assert plus_result["price_coins"] == settings.PLUS_PRICE_COINS // 2
    assert plus_result["annual_price_coins"] == settings.PLUS_ANNUAL_PRICE_COINS // 2
    assert plus_result["event_discount_percent"] == 50

    market_result = await market_api.market_list(user)
    assert market_result[0]["price"] == 500
    assert market_result[0]["original_price"] == 1000
    assert market_result[0]["discount_percent"] == 50


def test_admin_events_keyboard_contains_all_settings():
    admin_buttons = [
        button.text
        for row in get_admin_menu().inline_keyboard
        for button in row
    ]
    assert "🎪 Ивенты" in admin_buttons

    event_buttons = [
        button.text
        for row in get_events_menu(25, 50, 10, 20).inline_keyboard
        for button in row
    ]
    assert "🛒 Магазин: −25%" in event_buttons
    assert "💹 Биржа: −50%" in event_buttons
    assert "💎 Indy+: −10%" in event_buttons
    assert "🎴 Лимит попыток: 20" in event_buttons


@pytest.mark.asyncio
async def test_shop_purchase_uses_event_cost_and_limit(test_db, monkeypatch):
    monkeypatch.setattr(shop_api, "AsyncSessionLocal", test_db)
    async with test_db() as session:
        await update_event_settings(
            session,
            shop_discount_percent=25,
            shop_attempts_limit=settings.MAX_ATTEMPTS_PER_DAY + 5,
        )
        user = User(
            id=1,
            telegram_id=1001,
            username="eventuser",
            username_normalized="eventuser",
            balance=1000,
            daily_attempts=0,
            shop_attempts_today=0,
        )
        session.add(user)
        await session.commit()

    result = await shop_api.shop_buy_attempts(
        shop_api.ShopAttemptsRequest(attempts=2),
        user,
    )
    assert result["cost"] == 75
    assert result["new_balance"] == 925
    assert result["total_attempts"] == 2

    with pytest.raises(HTTPException):
        await shop_api.shop_buy_attempts(
            shop_api.ShopAttemptsRequest(attempts=14),
            user,
        )
