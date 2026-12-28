"""admin API routes."""

from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import func, select
from backend.core.config import settings
from backend.db.models import User
from backend.db.session import AsyncSessionLocal
from backend.api.common import get_current_user

router = APIRouter(prefix="/api", tags=["api"])


class CommandRequest(BaseModel):
    command: str
    args: list[str] = []
    flags: dict[str, str | bool] = {}


@router.post("/admin/command")
async def admin_command(
    payload: CommandRequest,
    user: User = Depends(get_current_user),
):
    if (
        user.telegram_id not in settings.OWNER_IDS
        and user.telegram_id not in settings.ADMIN_IDS
    ):
        raise HTTPException(403, "Insufficient permissions")

    async with AsyncSessionLocal() as session:
        result = await _dispatch_command(
            session, payload.command, payload.args, payload.flags
        )

    return {"result": result}


async def _dispatch_command(
    session,
    command: str,
    args: list[str],
    flags: dict[str, str | bool],
):
    from backend.db.models import User as UserModel, UserCard, Card

    if command == "system.stats":
        now = datetime.utcnow()
        day_ago = now - timedelta(days=1)
        week_ago = now - timedelta(days=7)

        players = (await session.execute(
            select(func.count(UserModel.id))
        )).scalar() or 0
        new_today = (await session.execute(
            select(func.count(UserModel.id)).where(UserModel.created_at > day_ago)
        )).scalar() or 0
        active_7d = (await session.execute(
            select(func.count(UserModel.id)).where(UserModel.updated_at > week_ago)
        )).scalar() or 0
        coins_in_game = (await session.execute(
            select(func.sum(UserModel.balance))
        )).scalar() or 0
        cards_in_play = (await session.execute(
            select(func.count(UserCard.id))
        )).scalar() or 0
        plus_active = (await session.execute(
            select(func.count(UserModel.id)).where(
                UserModel.plus_tier == "indy_plus",
                UserModel.plus_expires_at > now,
            )
        )).scalar() or 0

        return {
            "players": players,
            "newToday": new_today,
            "active7d": active_7d,
            "coinsInGame": coins_in_game,
            "cardsInPlay": cards_in_play,
            "plusActive": plus_active,
        }

    if command == "user.info":
        username = args[0].lstrip("@").lower()
        u = (await session.execute(
            select(UserModel).where(UserModel.username_normalized == username)
        )).scalar_one_or_none()

        if u is None:
            raise HTTPException(404, f"@{username} not found")

        return {
            "id": u.id,
            "telegramId": u.telegram_id,
            "username": u.username,
            "balance": u.balance,
            "pvpRating": u.pvp_rating,
            "pvpWins": u.pvp_wins,
            "pvpLosses": u.pvp_losses,
            "dailyStreak": u.daily_streak,
            "trustScore": u.trust_score,
            "plusTier": u.plus_tier,
            "plusExpiresAt": u.plus_expires_at.isoformat() if u.plus_expires_at else None,
            "banLevel": u.ban_level,
        }

    if command == "user.list":
        stmt = select(UserModel).order_by(UserModel.balance.desc())
        if flags.get("plus"):
            stmt = stmt.where(UserModel.plus_tier == "indy_plus")
        limit = int(flags.get("limit", 20)) if isinstance(flags.get("limit"), str) else 20
        stmt = stmt.limit(limit)
        users = (await session.execute(stmt)).scalars().all()

        return [
            {
                "id": u.id,
                "telegramId": u.telegram_id,
                "username": u.username,
                "balance": u.balance,
                "pvpRating": u.pvp_rating,
                "pvpWins": u.pvp_wins,
                "pvpLosses": u.pvp_losses,
                "dailyStreak": u.daily_streak,
                "trustScore": u.trust_score,
                "plusTier": u.plus_tier,
                "plusExpiresAt": u.plus_expires_at.isoformat() if u.plus_expires_at else None,
                "banLevel": u.ban_level,
            }
            for u in users
        ]

    if command == "user.search":
        query = str(flags.get("query", "")).lower()
        users = (await session.execute(
            select(UserModel)
            .where(UserModel.username_normalized.ilike(f"%{query}%"))
            .limit(20)
        )).scalars().all()

        return [
            {
                "id": u.id,
                "telegramId": u.telegram_id,
                "username": u.username,
                "balance": u.balance,
                "pvpRating": u.pvp_rating,
                "pvpWins": u.pvp_wins,
                "pvpLosses": u.pvp_losses,
                "dailyStreak": u.daily_streak,
                "trustScore": u.trust_score,
                "plusTier": u.plus_tier,
                "plusExpiresAt": None,
                "banLevel": u.ban_level,
            }
            for u in users
        ]

    if command == "user.ban":
        user_id = int(args[0])
        duration = str(flags.get("duration", "30d"))
        reason = str(flags.get("reason", "no reason"))

        target = await session.get(UserModel, user_id)
        if target is None:
            raise HTTPException(404, "user not found")

        target.ban_level = "ban"
        if duration == "perm":
            target.ban_expires_at = None
        else:
            days = 30
            if duration.endswith("d"):
                try:
                    days = int(duration[:-1])
                except ValueError:
                    days = 30
            elif duration.endswith("h"):
                try:
                    days = max(1, int(duration[:-1]) // 24)
                except ValueError:
                    days = 30
            target.ban_expires_at = datetime.utcnow() + timedelta(days=days)

        await session.commit()
        return {
            "ok": True,
            "username": target.username,
            "duration": duration,
            "reason": reason,
        }

    if command == "user.unban":
        user_id = int(args[0])
        target = await session.get(UserModel, user_id)
        if target is None:
            raise HTTPException(404, "user not found")
        target.ban_level = "none"
        target.ban_expires_at = None
        await session.commit()
        return {"ok": True, "username": target.username}

    if command == "user.set-balance":
        user_id = int(args[0])
        amount = int(flags.get("amount", 0))
        target = await session.get(UserModel, user_id)
        if target is None:
            raise HTTPException(404, "user not found")
        old = target.balance
        target.balance = amount
        await session.commit()
        return {
            "ok": True,
            "username": target.username,
            "old": old,
            "new": amount,
        }

    if command == "card.list":
        stmt = select(Card).where(Card.is_active == True)
        if flags.get("rarity"):
            stmt = stmt.where(Card.rarity == flags["rarity"])
        limit = int(flags.get("limit", 20)) if isinstance(flags.get("limit"), str) else 20
        stmt = stmt.limit(limit)
        cards = (await session.execute(stmt)).scalars().all()

        return [
            {
                "id": c.id,
                "name": c.name,
                "rarity": c.rarity,
                "team": c.team,
                "year": c.year,
                "price": c.current_price,
                "imageUrl": f"/api/cards/{c.id}/image" if c.image_file_id else None,
                "count": 0,
                "maxSupply": c.max_supply,
                "issued": c.issued,
            }
            for c in cards
        ]

    if command == "card.info":
        card_id = int(flags.get("id", 0))
        c = await session.get(Card, card_id)
        if c is None:
            raise HTTPException(404, "card not found")

        return {
            "id": c.id,
            "name": c.name,
            "rarity": c.rarity,
            "team": c.team,
            "year": c.year,
            "price": c.current_price,
            "imageUrl": f"/api/cards/{c.id}/image" if c.image_file_id else None,
            "count": 0,
            "maxSupply": c.max_supply,
            "issued": c.issued,
        }

    if command == "card.set-price":
        card_id = int(flags.get("id", 0))
        price = int(flags.get("price", 0))
        c = await session.get(Card, card_id)
        if c is None:
            raise HTTPException(404, "card not found")
        old = c.current_price
        c.current_price = price
        await session.commit()
        return {"ok": True, "name": c.name, "old": old, "new": price}

    if command == "card.give":
        user_id = int(args[0])
        card_id = int(flags.get("id", 0))
        u = await session.get(UserModel, user_id)
        if u is None:
            raise HTTPException(404, "user not found")
        c = await session.get(Card, card_id)
        if c is None:
            raise HTTPException(404, "card not found")

        session.add(UserCard(user_id=u.id, card_id=c.id, acquired_price=0))
        await session.commit()
        return {"ok": True, "username": u.username, "card": c.name}

    raise HTTPException(400, f"unknown command: {command}")


class PushRequest(BaseModel):
    title: str
    text: str
    icon: str
    btn_text: str | None = None
    btn_action: str | None = None


@router.post("/admin/push")
async def send_custom_push(payload: PushRequest, user: User = Depends(get_current_user)):
    if user.telegram_id not in settings.OWNER_IDS and user.telegram_id not in settings.ADMIN_IDS:
        raise HTTPException(403, "Нет прав")

    from backend.services.notifications import notify_many
    async with AsyncSessionLocal() as session:
        users = (await session.execute(select(User.id))).scalars().all()
        await notify_many(session, list(users), "broadcast", payload.title, payload.text, payload.icon, "blue", payload.btn_action)
        await session.commit()
    return {"ok": True, "sent": len(users)}
