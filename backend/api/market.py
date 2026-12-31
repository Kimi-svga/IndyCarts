"""market API routes."""

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from backend.db.models import Card, User, UserCard
from backend.db.session import AsyncSessionLocal
from backend.api.common import get_current_user
from backend.services.events import get_event_settings, get_market_price

router = APIRouter(prefix="/api", tags=["api"])


class MarketBuyRequest(BaseModel):
    card_id: int


@router.get("/market/list")
async def market_list(user: User = Depends(get_current_user)):
    async with AsyncSessionLocal() as session:
        cards = (await session.execute(
            select(Card)
            .where(Card.is_active == True, Card.is_sellable == True)
            .order_by(Card.current_price.desc())
            .limit(30)
        )).scalars().all()
        event = await get_event_settings(session)
        discount = event.market_discount_percent

    return [
        {
            "id": c.id,
            "name": c.name,
            "rarity": c.rarity,
            "team": c.team,
            "year": c.year,
            "price": get_market_price(c.current_price, event),
            "original_price": c.current_price,
            "discount_percent": discount,
            "base_price": c.base_price,
            "image_url": f"/api/cards/{c.id}/image" if c.image_file_id else None,
            "max_supply": c.max_supply,
            "issued": c.issued,
        }
        for c in cards
    ]


@router.post("/market/buy")
async def market_buy(
    payload: MarketBuyRequest,
    user: User = Depends(get_current_user),
):
    async with AsyncSessionLocal() as session:
        user_row = await session.get(User, user.id)
        if user_row is None:
            raise HTTPException(404, "User not found")

        card = await session.get(Card, payload.card_id)
        if card is None or not card.is_active:
            raise HTTPException(404, "Карта не найдена")
        if not card.is_sellable:
            raise HTTPException(400, "Карта не продаётся")

        event = await get_event_settings(session)
        price = get_market_price(card.current_price, event)

        if user_row.balance < price:
            raise HTTPException(400, f"Нужно {price:,} монет")

        if card.max_supply is not None and card.issued >= card.max_supply:
            raise HTTPException(400, "Тираж исчерпан")

        serial = None
        if card.max_supply is not None:
            card.issued += 1
            serial = card.issued

        user_row.balance -= price

        session.add(UserCard(
            user_id=user_row.id,
            card_id=card.id,
            acquired_price=price,
            serial_number=serial,
        ))

        await session.commit()

        return {
            "ok": True,
            "card_name": card.name,
            "price": price,
            "discount_percent": event.market_discount_percent,
            "new_balance": user_row.balance,
            "serial": serial,
        }
