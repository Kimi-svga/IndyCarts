"""ref API routes."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from backend.bot_instance import bot
from backend.db.models import Referral, User
from backend.db.session import AsyncSessionLocal
from backend.api.common import get_current_user

router = APIRouter(prefix="/api", tags=["api"])


@router.get("/ref")
async def referral_info(user: User = Depends(get_current_user)):
    from backend.core.constants import REFERRAL_BONUS_MONEY, REFERRAL_BONUS_ATTEMPTS

    async with AsyncSessionLocal() as session:
        user_row = await session.get(User, user.id)
        if user_row is None:
            raise HTTPException(404, "User not found")

        refs_count = (await session.execute(
            select(func.count(Referral.id)).where(Referral.referrer_id == user_row.id)
        )).scalar() or 0
        top = (await session.execute(
            select(User.username, User.referral_count)
            .where(User.referral_count > 0)
            .order_by(User.referral_count.desc())
            .limit(10)
        )).all()

    try:
        bot_info = await bot.get_me()
        bot_username = bot_info.username or "IndyCarts_bot"
    except Exception:
        bot_username = "IndyCarts_bot"

    link = f"https://t.me/{bot_username}?start=ref_{user_row.telegram_id}"
    return {
        "link": link,
        "referrals_count": refs_count,
        "bonus_money": REFERRAL_BONUS_MONEY,
        "bonus_attempts": REFERRAL_BONUS_ATTEMPTS,
        "top": [
            {"username": username, "count": count}
            for username, count in top
        ],
    }
