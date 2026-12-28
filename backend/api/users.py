"""users API routes."""

from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from backend.core.config import settings
from backend.db.models import AdminRole, Card, Clan, ClanMember, Friend, User, UserCard
from backend.db.session import AsyncSessionLocal
from backend.api.common import get_current_user
from backend.services.clan import can_use_clan_badge

router = APIRouter(prefix="/api", tags=["api"])


async def _get_clan_profile(session: AsyncSession, user: User) -> dict | None:
    member = (await session.execute(
        select(ClanMember).where(ClanMember.user_id == user.id)
    )).scalar_one_or_none()
    if member is None:
        return None

    clan = await session.get(Clan, member.clan_id)
    if clan is None or not clan.is_active:
        return None

    can_display_badge = can_use_clan_badge(clan, user)
    return {
        "id": clan.id,
        "name": clan.name,
        "tag": clan.tag,
        "level": clan.level,
        "role": member.role,
        "badge": clan.badge if can_display_badge else None,
        "is_owner": clan.owner_id == user.id,
        "can_display_badge": can_display_badge,
    }


@router.get("/me")
async def get_me(user: User = Depends(get_current_user)):
    async with AsyncSessionLocal() as session:
        cards_count = (await session.execute(
            select(func.count(UserCard.id)).where(UserCard.user_id == user.id)
        )).scalar() or 0

        collection_value = (await session.execute(
            select(func.sum(Card.current_price))
            .join(UserCard, UserCard.card_id == Card.id)
            .where(UserCard.user_id == user.id)
        )).scalar() or 0

        # ─── badges ───
        badges = []
        if user.telegram_id in settings.OWNER_IDS:
            badges.append("team")
        if (
            user.plus_tier == "indy_plus"
            and user.plus_expires_at
            and user.plus_expires_at > datetime.utcnow()
        ):
            badges.append("plus")
        if user.trust_score >= 100:
            badges.append("trader")
        admin_role = (await session.execute(
            select(AdminRole).where(
                AdminRole.user_id == user.id,
                AdminRole.is_active == True,
            )
        )).scalar_one_or_none()
        if admin_role:
            badges.append("admin")

        if user.telegram_id in settings.OWNER_IDS:
            role = "owner"
        elif user.telegram_id in settings.ADMIN_IDS:
            role = "admin"
        elif admin_role:
            role = admin_role.role
        else:
            role = "player"

        clan_profile = await _get_clan_profile(session, user)

    return {
        "telegram_id": user.telegram_id,
        "username": user.username,
        "balance": user.balance,
        "cards_count": cards_count,
        "collection_value": int(collection_value),
        "pvp_rating": user.pvp_rating,
        "pvp_wins": user.pvp_wins,
        "pvp_losses": user.pvp_losses,
        "daily_streak": user.daily_streak,
        "trust_score": user.trust_score,
        "daily_attempts": user.daily_attempts,
        "plus_tier": user.plus_tier,
        "plus_expires_at": user.plus_expires_at.isoformat() if user.plus_expires_at else None,
        "ban_level": user.ban_level,
        "created_at": user.created_at.isoformat(),
        "badges": badges,
        "custom_title": user.custom_title,
        "snowflakes": user.snowflakes,
        "role": role,
        "clan": clan_profile,

    }


@router.get("/user/{username}")
async def get_player_profile(username: str, user: User = Depends(get_current_user)):
    target_name = username.lstrip("@").lower()

    async with AsyncSessionLocal() as session:
        target = (await session.execute(select(User).where(User.username_normalized == target_name))).scalar_one_or_none()
        if target is None:
            raise HTTPException(404, "Игрок не найден")

        cards_count = (await session.execute(select(func.count(UserCard.id)).where(UserCard.user_id == target.id))).scalar() or 0
        collection_value = (await session.execute(select(func.sum(Card.current_price)).join(UserCard, UserCard.card_id == Card.id).where(UserCard.user_id == target.id))).scalar() or 0

        clan_data = await _get_clan_profile(session, target)

        is_friend = (await session.execute(
            select(Friend).where(Friend.user_id == user.id, Friend.friend_id == target.id)
        )).scalar_one_or_none() is not None

        badges = []
        if target.telegram_id in settings.OWNER_IDS:
            badges.append("team")
        if target.plus_tier == "indy_plus" and target.plus_expires_at and target.plus_expires_at > datetime.utcnow():
            badges.append("plus")
        if target.trust_score >= 100:
            badges.append("trader")

        admin_role = (await session.execute(
            select(AdminRole).where(AdminRole.user_id == target.id, AdminRole.is_active == True)
        )).scalar_one_or_none()
        if admin_role:
            badges.append("admin")

        pinned = (await session.execute(
            select(Card).join(UserCard, UserCard.card_id == Card.id)
            .where(UserCard.user_id == target.id).order_by(Card.current_price.desc()).limit(3)
        )).scalars().all()

        return {
            "telegram_id": target.telegram_id, "username": target.username,
            "balance": target.balance, "pvp_rating": target.pvp_rating,
            "pvp_wins": target.pvp_wins, "pvp_losses": target.pvp_losses,
            "daily_streak": target.daily_streak, "cards_count": cards_count,
            "collection_value": int(collection_value), "clan": clan_data,
            "badges": badges, "is_friend": is_friend,
            "pinned_cards": [
                {"id": c.id, "name": c.name, "rarity": c.rarity, "image_url": f"/api/cards/{c.id}/image" if c.image_file_id else None, "price": c.current_price}
                for c in pinned
            ]
        }


@router.get("/users/search")
async def search_users_public(
    query: str,
    user: User = Depends(get_current_user),
):
    """Публичный поиск игроков. Возвращает только безопасные поля."""
    q = query.strip().lstrip("@").lower()
    if len(q) < 2:
        return []

    async with AsyncSessionLocal() as session:
        users = (await session.execute(
            select(User)
            .where(User.username_normalized.ilike(f"%{q}%"))
            .limit(10)
        )).scalars().all()

    return [
        {
            "username": u.username,
            "telegram_id": u.telegram_id,
            "pvp_rating": u.pvp_rating,
            "plus_tier": u.plus_tier,
            "daily_streak": u.daily_streak,
        }
        for u in users
    ]
