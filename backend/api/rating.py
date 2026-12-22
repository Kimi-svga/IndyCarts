"""rating API routes."""

from fastapi import APIRouter, Depends
from sqlalchemy import select
from backend.db.models import User
from backend.db.session import AsyncSessionLocal
from backend.api.common import get_current_user

router = APIRouter(prefix="/api", tags=["api"])


@router.get("/rating")
async def get_rating(user: User = Depends(get_current_user)):
    async with AsyncSessionLocal() as session:
        money_top = (await session.execute(
            select(User).order_by(User.balance.desc()).limit(10)
        )).scalars().all()

        season_top = (await session.execute(
            select(User).order_by(User.pvp_rating.desc()).limit(10)
        )).scalars().all()

        eternal_top = (await session.execute(
            select(User).order_by(User.pvp_wins_total.desc()).limit(10)
        )).scalars().all()

    def fmt(u, i):
        return {
            "rank": i + 1,
            "username": u.username,
            "balance": u.balance,
            "pvp_rating": u.pvp_rating,
            "pvp_wins_total": u.pvp_wins_total,
            "pvp_losses_total": u.pvp_losses_total,
            "collection_value": 0,
        }

    return {
        "money": [fmt(u, i) for i, u in enumerate(money_top)],
        "season": [fmt(u, i) for i, u in enumerate(season_top)],
        "eternal": [fmt(u, i) for i, u in enumerate(eternal_top)],
    }
