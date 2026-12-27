"""plus API routes."""

from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import func, select
from backend.core.config import settings
from backend.db.models import Card, Subscription, SubscriptionPayment, User, UserCard
from backend.db.session import AsyncSessionLocal
from backend.api.common import get_current_user
from backend.services.plus import calculate_plus_expiration, get_plus_plan
from backend.services.events import get_event_settings

router = APIRouter(prefix="/api", tags=["api"])


class PlusBuyCoinsRequest(BaseModel):
    annual: bool = False


@router.get("/plus/info")
async def plus_info(user: User = Depends(get_current_user)):
    async with AsyncSessionLocal() as session:
        user_row = await session.get(User, user.id)
        if user_row is None:
            raise HTTPException(404, "User not found")

        event = await get_event_settings(session)
        monthly_plan = get_plus_plan(False, event.plus_discount_percent)
        annual_plan = get_plus_plan(True, event.plus_discount_percent)

        now = datetime.utcnow()
        is_active = bool(
            user_row.plus_tier == "indy_plus"
            and user_row.plus_expires_at
            and user_row.plus_expires_at > now
        )
        days_left = (
            max(0, (user_row.plus_expires_at - now).days)
            if is_active and user_row.plus_expires_at
            else 0
        )
        daily_case_claimed = bool(
            user_row.last_plus_case_at
            and user_row.last_plus_case_at.date() == now.date()
        )

        return {
            "is_active": is_active,
            "expires_at": (
                user_row.plus_expires_at.isoformat()
                if user_row.plus_expires_at else None
            ),
            "days_left": days_left,
            "balance": user_row.balance,
            "price_coins": monthly_plan.price_coins,
            "price_stars": monthly_plan.price_stars,
            "duration_days": monthly_plan.duration_days,
            "annual_price_coins": annual_plan.price_coins,
            "annual_price_stars": annual_plan.price_stars,
            "annual_duration_days": annual_plan.duration_days,
            "annual_discount_percent": settings.PLUS_ANNUAL_DISCOUNT_PERCENT,
            "event_discount_percent": event.plus_discount_percent,
            "daily_case_available": is_active and not daily_case_claimed,
            "daily_case_claimed": daily_case_claimed,
        }


@router.post("/plus/buy-coins")
async def plus_buy_coins(
    payload: PlusBuyCoinsRequest | None = None,
    user: User = Depends(get_current_user),
):
    async with AsyncSessionLocal() as session:
        user_row = (await session.execute(
            select(User).where(User.id == user.id).with_for_update()
        )).scalar_one_or_none()
        if user_row is None:
            raise HTTPException(404, "User not found")

        event = await get_event_settings(session)
        plan = get_plus_plan(
            payload.annual if payload else False,
            event.plus_discount_percent,
        )
        price = plan.price_coins
        if user_row.balance < price:
            raise HTTPException(400, f"Нужно {price:,} монет")

        now = datetime.utcnow()
        new_expires = calculate_plus_expiration(
            user_row.plus_expires_at,
            now,
            plan.duration_days,
        )

        user_row.balance -= price
        user_row.plus_tier = "indy_plus"
        user_row.plus_expires_at = new_expires
        user_row.priority_support = True

        subscription = (await session.execute(
            select(Subscription).where(Subscription.user_id == user_row.id)
        )).scalar_one_or_none()
        if subscription is None:
            session.add(Subscription(
                user_id=user_row.id,
                tier="indy_plus",
                started_at=now,
                expires_at=new_expires,
                payment_method="coins",
                total_paid_coins=price,
            ))
        else:
            subscription.tier = "indy_plus"
            subscription.expires_at = new_expires
            subscription.payment_method = "coins"
            subscription.renewals_count += 1
            subscription.total_paid_coins += price

        session.add(SubscriptionPayment(
            user_id=user_row.id,
            method="coins",
            amount=price,
            period_start=now,
            period_end=new_expires,
        ))
        await session.commit()

        return {
            "ok": True,
            "expires_at": new_expires.isoformat(),
            "balance": user_row.balance,
            "annual": plan.annual,
            "duration_days": plan.duration_days,
            "price_coins": price,
            "event_discount_percent": event.plus_discount_percent,
        }


@router.post("/plus/daily-case")
async def plus_daily_case(user: User = Depends(get_current_user)):
    async with AsyncSessionLocal() as session:
        user_row = (await session.execute(
            select(User).where(User.id == user.id).with_for_update()
        )).scalar_one_or_none()
        if user_row is None:
            raise HTTPException(404, "User not found")

        now = datetime.utcnow()
        is_active = bool(
            user_row.plus_tier == "indy_plus"
            and user_row.plus_expires_at
            and user_row.plus_expires_at > now
        )
        if not is_active:
            raise HTTPException(403, "Только для Indy+")
        if (
            user_row.last_plus_case_at
            and user_row.last_plus_case_at.date() == now.date()
        ):
            raise HTTPException(400, "Ты уже получал кейс сегодня")

        card = (await session.execute(
            select(Card)
            .where(
                Card.rarity.in_(["rare", "epic", "mythic", "legendary"]),
                Card.is_active == True,
            )
            .order_by(func.random())
            .limit(1)
        )).scalar_one_or_none()
        if card is None:
            raise HTTPException(404, "Нет доступных карт")

        session.add(UserCard(
            user_id=user_row.id,
            card_id=card.id,
            acquired_price=0,
        ))
        user_row.last_plus_case_at = now
        await session.commit()

        return {
            "ok": True,
            "card": {
                "id": card.id,
                "name": card.name,
                "rarity": card.rarity,
                "price": card.current_price,
                "image_url": (
                    f"/api/cards/{card.id}/image"
                    if card.image_file_id else None
                ),
            },
        }


@router.get("/plus/benefits")
async def plus_benefits():
    async with AsyncSessionLocal() as session:
        event = await get_event_settings(session)
        monthly_plan = get_plus_plan(False, event.plus_discount_percent)
        annual_plan = get_plus_plan(True, event.plus_discount_percent)

    return {
        "price_stars": monthly_plan.price_stars,
        "price_coins": monthly_plan.price_coins,
        "duration_days": monthly_plan.duration_days,
        "annual_price_stars": annual_plan.price_stars,
        "annual_price_coins": annual_plan.price_coins,
        "annual_duration_days": annual_plan.duration_days,
        "annual_discount_percent": settings.PLUS_ANNUAL_DISCOUNT_PERCENT,
        "event_discount_percent": event.plus_discount_percent,
        "benefits": [
            {"icon": "lucide:zap", "title": "Больше дропа", "value": f"+{settings.PLUS_BONUS_ATTEMPTS} в день", "desc": f"{settings.PLUS_DAILY_ATTEMPTS} попыток вместо {settings.DAILY_ATTEMPTS}."},
            {"icon": "lucide:swords", "title": "PvP Множитель", "value": f"x{settings.PLUS_PVP_MULTIPLIER} рейтинг", "desc": "Быстрее поднимайся в топ."},
            {"icon": "lucide:percent", "title": "Аукцион", "value": f"{settings.PLUS_AUCTION_COMMISSION}% комиссия", "desc": f"Вместо 10% отдаешь только {settings.PLUS_AUCTION_COMMISSION}%."},
            {"icon": "lucide:shield", "title": "Кланы", "value": "Бесплатно", "desc": "Создание клана за 0 монет."},
            {"icon": "lucide:gift", "title": "Подарки", "value": "Каждый месяц", "desc": "Эксклюзивные карты и монеты."},
            {"icon": "lucide:snowflake", "title": "Ежедневные снежинки", "value": f"+{settings.PLUS_DAILY_SNOWFLAKES_BONUS} в день", "desc": "Дополнительно к базовым 50 в боте."}
        ]
    }
