"""shop API routes."""

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from backend.core.config import settings
from backend.db.models import User
from backend.db.session import AsyncSessionLocal
from backend.api.common import get_current_user
from backend.services.events import (
    get_event_settings,
    get_shop_attempt_cost,
    get_shop_attempts_limit,
)
from backend.services.plus import get_plus_plan

router = APIRouter(prefix="/api", tags=["api"])


class ShopAttemptsRequest(BaseModel):
    attempts: int


@router.get("/shop/info")
async def shop_info(user: User = Depends(get_current_user)):
    async with AsyncSessionLocal() as session:
        event = await get_event_settings(session)
        monthly_plan = get_plus_plan(False, event.plus_discount_percent)
        annual_plan = get_plus_plan(True, event.plus_discount_percent)
        packages = [
            {
                "amount": amount,
                "cost": get_shop_attempt_cost(amount, event),
            }
            for amount in (2, 5, 10)
        ]

    return {
        "coin_per_attempt": get_shop_attempt_cost(1, event),
        "max_attempts_per_day": get_shop_attempts_limit(event),
        "shop_attempts_today": user.shop_attempts_today,
        "balance": user.balance,
        "shop_discount_percent": event.shop_discount_percent,
        "attempt_packages": packages,
        "plus_price_coins": monthly_plan.price_coins,
        "plus_price_stars": monthly_plan.price_stars,
        "plus_duration_days": monthly_plan.duration_days,
        "plus_annual_price_coins": annual_plan.price_coins,
        "plus_annual_price_stars": annual_plan.price_stars,
        "plus_annual_duration_days": annual_plan.duration_days,
        "plus_annual_discount_percent": settings.PLUS_ANNUAL_DISCOUNT_PERCENT,
        "plus_event_discount_percent": event.plus_discount_percent,
    }


@router.post("/shop/attempts")
async def shop_buy_attempts(
    payload: ShopAttemptsRequest,
    user: User = Depends(get_current_user),
):
    from datetime import date

    if payload.attempts <= 0:
        raise HTTPException(400, "Количество > 0")

    async with AsyncSessionLocal() as session:
        event = await get_event_settings(session)
        cost = get_shop_attempt_cost(payload.attempts, event)
        limit = get_shop_attempts_limit(event)
        user_row = await session.get(User, user.id)
        if user_row is None:
            raise HTTPException(404, "User not found")

        today = date.today()
        if user_row.last_shop_date != today:
            user_row.shop_attempts_today = 0
            user_row.last_shop_date = today

        if user_row.shop_attempts_today + payload.attempts > limit:
            raise HTTPException(400, f"Лимит {limit} попыток в день")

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
            "discount_percent": event.shop_discount_percent,
            "max_attempts_per_day": limit,
        }
