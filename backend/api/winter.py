"""winter API routes."""

from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import func, select
from backend.db.models import User
from backend.db.models import AdventOpen, WinterShopItem, UserCard as UC, Card as C
from backend.db.session import AsyncSessionLocal
from backend.core.constants import (
    ADVENT_REWARDS, WINTER_EVENT_START, WINTER_EVENT_END,
    WINTER_OPEN_WINDOW_HOURS,
)
from backend.api.common import get_current_user

router = APIRouter(prefix="/api", tags=["api"])


class AdventOpenRequest(BaseModel):
    day: int


class WinterBuyRequest(BaseModel):
    item_id: int


@router.get("/advent/list")
async def advent_list(user: User = Depends(get_current_user)):
    async with AsyncSessionLocal() as session:
        opened = (await session.execute(
            select(AdventOpen.day).where(AdventOpen.user_id == user.id)
        )).scalars().all()
        opened_set = set(opened)

        user_row = await session.get(User, user.id)
        snowflakes = user_row.snowflakes if user_row else 0

    now = datetime.utcnow()
    result = []
    for day in range(WINTER_EVENT_START, WINTER_EVENT_END + 1):
        reward_type, amount, icon, label = ADVENT_REWARDS.get(day, ("money", 0, "lucide:gift", "?"))

        day_date = datetime(now.year, 12, day)
        is_available = (
            now >= day_date
            and now <= day_date + timedelta(hours=WINTER_OPEN_WINDOW_HOURS)
            and day not in opened_set
        )

        result.append({
            "day": day,
            "is_opened": day in opened_set,
            "is_available": is_available,
            "icon": icon,
            "label": label,
        })

    return {"days": result, "snowflakes": snowflakes}


@router.post("/advent/open")
async def advent_open(payload: AdventOpenRequest, user: User = Depends(get_current_user)):
    day = payload.day

    if day < WINTER_EVENT_START or day > WINTER_EVENT_END:
        raise HTTPException(400, "Неверный день")

    now = datetime.utcnow()
    day_date = datetime(now.year, 12, day)

    if now < day_date:
        raise HTTPException(400, "Ещё рано")

    if now > day_date + timedelta(hours=WINTER_OPEN_WINDOW_HOURS):
        raise HTTPException(400, "День уже прошёл")

    async with AsyncSessionLocal() as session:
        user_row = await session.get(User, user.id)
        if user_row is None:
            raise HTTPException(404, "User not found")

        if user_row.ban_level == "ban":
            raise HTTPException(403, "Аккаунт заблокирован")

        existing = (await session.execute(
            select(AdventOpen).where(AdventOpen.user_id == user_row.id, AdventOpen.day == day)
        )).scalar_one_or_none()

        if existing:
            raise HTTPException(400, "Уже открыто")

        reward_type, amount, icon, label = ADVENT_REWARDS.get(day, ("money", 0, "lucide:gift", "?"))

        if reward_type == "money":
            user_row.balance += amount
        elif reward_type == "snowflakes":
            user_row.snowflakes += amount
        elif reward_type == "attempts":
            user_row.daily_attempts += amount
        elif reward_type == "card":
            rarity = amount if isinstance(amount, str) else None
            stmt = select(C).where(C.is_active == True)
            if rarity:
                stmt = stmt.where(C.rarity == rarity)
            card = (await session.execute(stmt.order_by(func.random()).limit(1))).scalar_one_or_none()
            if card is None:
                raise HTTPException(404, "Карта-приз не найдена")
            session.add(UC(user_id=user_row.id, card_id=card.id, acquired_price=0))

        session.add(AdventOpen(user_id=user_row.id, day=day))

        try:
            await session.commit()
        except Exception:
            await session.rollback()
            raise HTTPException(400, "Уже открыто")

        return {
            "ok": True,
            "label": label,
            "type": reward_type,
            "snowflakes": user_row.snowflakes,
            "balance": user_row.balance,
        }


@router.get("/winter-shop/list")
async def winter_shop_list(user: User = Depends(get_current_user)):
    async with AsyncSessionLocal() as session:
        items = (await session.execute(
            select(WinterShopItem).where(WinterShopItem.is_active == True)
        )).scalars().all()

        user_row = await session.get(User, user.id)
        snowflakes = user_row.snowflakes if user_row else 0

    return {
        "items": [
            {
                "id": item.id,
                "name": item.name,
                "description": item.description,
                "price": item.price,
                "icon": item.icon,
                "image_url": f"/api/cards/{item.card_id}/image" if item.card_id else None,
            }
            for item in items
        ],
        "snowflakes": snowflakes,
    }


@router.post("/winter-shop/buy")
async def winter_shop_buy(payload: WinterBuyRequest, user: User = Depends(get_current_user)):
    async with AsyncSessionLocal() as session:
        user_row = await session.get(User, user.id)
        if user_row is None:
            raise HTTPException(404, "User not found")

        if user_row.ban_level == "ban":
            raise HTTPException(403, "Аккаунт заблокирован")

        item = await session.get(WinterShopItem, payload.item_id)
        if item is None or not item.is_active:
            raise HTTPException(404, "Товар не найден")

        if user_row.snowflakes < item.price:
            raise HTTPException(400, f"Нужно {item.price} снежинок")

        user_row.snowflakes -= item.price

        if item.card_id:
            card = await session.get(C, item.card_id)
            if card is None:
                raise HTTPException(404, "Карта не найдена")
            session.add(UC(user_id=user_row.id, card_id=card.id, acquired_price=0))

        await session.commit()

        return {
            "ok": True,
            "name": item.name,
            "snowflakes": user_row.snowflakes,
        }


@router.post("/winter/easter-egg")
async def winter_easter_egg(user: User = Depends(get_current_user)):
    async with AsyncSessionLocal() as session:
        user_row = await session.get(User, user.id)
        if user_row is None:
            raise HTTPException(404, "User not found")

        if user_row.easter_egg_claimed:
            raise HTTPException(400, "Уже получено")

        user_row.easter_egg_claimed = True
        user_row.snowflakes += 50

        await session.commit()

        return {
            "ok": True,
            "reward": 50,
            "snowflakes": user_row.snowflakes,
        }
