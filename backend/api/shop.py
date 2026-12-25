"""shop API routes."""

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from backend.core.config import settings
from backend.db.models import User
from backend.db.session import AsyncSessionLocal
from backend.api.common import get_current_user

router = APIRouter(prefix="/api", tags=["api"])


class ShopAttemptsRequest(BaseModel):
    attempts: int


@router.get("/shop/info")
async def shop_info(user: User = Depends(get_current_user)):
    return {
        "coin_per_attempt": settings.SHOP_COIN_PER_ATTEMPT,
        "max_attempts_per_day": settings.MAX_ATTEMPTS_PER_DAY,
        "shop_attempts_today": user.shop_attempts_today,
        "balance": user.balance,
        "plus_price_coins": settings.PLUS_PRICE_COINS,
        "plus_price_stars": settings.PLUS_PRICE_STARS,
        "plus_duration_days": settings.PLUS_DURATION_DAYS,
        "plus_annual_price_coins": settings.PLUS_ANNUAL_PRICE_COINS,
        "plus_annual_price_stars": settings.PLUS_ANNUAL_PRICE_STARS,
        "plus_annual_duration_days": settings.PLUS_ANNUAL_DURATION_DAYS,
        "plus_annual_discount_percent": settings.PLUS_ANNUAL_DISCOUNT_PERCENT,
    }


@router.post("/shop/attempts")
async def shop_buy_attempts(
    payload: ShopAttemptsRequest,
    user: User = Depends(get_current_user),
):
    from datetime import date

    if payload.attempts <= 0:
        raise HTTPException(400, "Количество > 0")

    cost = payload.attempts * settings.SHOP_COIN_PER_ATTEMPT

    async with AsyncSessionLocal() as session:
        user_row = await session.get(User, user.id)
        if user_row is None:
            raise HTTPException(404, "User not found")

        today = date.today()
        if user_row.last_shop_date != today:
            user_row.shop_attempts_today = 0
            user_row.last_shop_date = today

        if user_row.shop_attempts_today + payload.attempts > settings.MAX_ATTEMPTS_PER_DAY:
            raise HTTPException(400, f"Лимит {settings.MAX_ATTEMPTS_PER_DAY} попыток в день")

        if user_row.balance < cost:
            raise HTTPException(400, f"Нужно {cost:,} монет")

        user_row.balance -= cost
        user_row.daily_attempts += payload.attempts
        user_row.shop_attempts_today += payload.attempts

        await session.commit()

        return {
            "ok": True,
            "attempts": payload.attempts,
            "cost": cost,
            "new_balance": user_row.balance,
            "total_attempts": user_row.daily_attempts,
        }
