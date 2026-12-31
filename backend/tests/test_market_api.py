import pytest
from fastapi import HTTPException
from sqlalchemy import select

from backend.api import market as market_api
from backend.db.models import Card, User, UserCard


@pytest.mark.asyncio
async def test_market_api_hides_and_rejects_non_sellable_cards(test_db, monkeypatch):
    monkeypatch.setattr(market_api, "AsyncSessionLocal", test_db)

    async with test_db() as session:
        user = User(
            id=1,
            telegram_id=1001,
            username="marketuser",
            username_normalized="marketuser",
            balance=5000,
        )
        sellable = Card(
            id=1,
            name="Sellable card",
            rarity="basic",
            base_price=1000,
            current_price=1000,
            floor_price=300,
            ceiling_price=5000,
            is_active=True,
            is_sellable=True,
        )
        non_sellable = Card(
            id=2,
            name="Exclusive card",
            rarity="basic",
            base_price=2000,
            current_price=2000,
            floor_price=600,
            ceiling_price=10000,
            is_active=True,
            is_sellable=False,
        )
        session.add_all([user, sellable, non_sellable])
        await session.commit()

    listed = await market_api.market_list(user)
    assert [card["id"] for card in listed] == [1]

    with pytest.raises(HTTPException) as error:
        await market_api.market_buy(
            market_api.MarketBuyRequest(card_id=non_sellable.id),
            user,
        )
    assert error.value.status_code == 400

    async with test_db() as session:
        assert (await session.get(User, 1)).balance == 5000
        cards = (await session.execute(
            select(UserCard).where(UserCard.user_id == 1)
        )).scalars().all()
        assert cards == []
