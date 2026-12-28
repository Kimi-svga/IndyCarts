"""cards API routes."""

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel
from sqlalchemy import func, select
from backend.bot_instance import bot
from backend.db.models import Card, User, UserCard
from backend.db.session import AsyncSessionLocal
from backend.api.common import CACHE_DIR, get_current_user

router = APIRouter(prefix="/api", tags=["api"])


@router.get("/cards")
async def get_cards(user: User = Depends(get_current_user)):
    async with AsyncSessionLocal() as session:
        rows = (await session.execute(
            select(
                Card,
                func.count(UserCard.id).label("count"),
            )
            .join(UserCard, UserCard.card_id == Card.id)
            .where(UserCard.user_id == user.id)
            .group_by(Card.id)
            .order_by(Card.rarity, Card.name)
        )).all()

    return [
        {
            "id": card.id,
            "name": card.name,
            "rarity": card.rarity,
            "team": card.team,
            "year": card.year,
            "price": card.current_price,
            "image_url": f"/api/cards/{card.id}/image" if card.image_file_id else None,
            "count": count,
            "max_supply": card.max_supply,
            "issued": card.issued,
        }
        for card, count in rows
    ]


@router.get("/cards/{card_id}/image")
async def get_card_image(card_id: int):
    cache_file = CACHE_DIR / f"{card_id}.jpg"
    if cache_file.exists() and cache_file.stat().st_size > 0:
        return FileResponse(
            cache_file,
            media_type="image/jpeg",
            headers={"Cache-Control": "public, max-age=86400"},
        )

    async with AsyncSessionLocal() as session:
        card = await session.get(Card, card_id)

    if card is None:
        raise HTTPException(404, "Card not found")
    if not card.image_file_id:
        raise HTTPException(404, "Card has no image")

    try:
        file = await bot.get_file(card.image_file_id)
        await bot.download_file(file.file_path, destination=cache_file)
    except Exception as e:
        raise HTTPException(500, f"Download failed: {type(e).__name__}: {e}")

    return FileResponse(
        cache_file,
        media_type="image/jpeg",
        headers={"Cache-Control": "public, max-age=86400"},
    )


@router.post("/drop")
async def drop_card(user: User = Depends(get_current_user)):
    from backend.services.drop import Drop
    from backend.services.clan import award_clan_score, get_clan_bonuses, get_user_clan

    async with AsyncSessionLocal() as session:
        user_row = await session.get(User, user.id)
        if user_row is None:
            raise HTTPException(404, "User not found")

        if user_row.daily_attempts <= 0:
            raise HTTPException(400, "Попытки закончились")

        clan, _ = await get_user_clan(session, user_row.id)
        bonuses = get_clan_bonuses(clan.level, clan) if clan else None
        drop_bonus = bonuses.drop_bonus if bonuses else 0.0

        card, is_iw, is_cursed = await Drop.drop_card_with_bonus(session, drop_bonus)

        if card is None:
            raise HTTPException(500, "Нет карт в базе")

        serial = None
        if card.max_supply is not None:
            serial = card.issued

        session.add(UserCard(
            user_id=user_row.id,
            card_id=card.id,
            is_iw=is_iw,
            is_cursed=is_cursed,
            acquired_price=card.current_price,
            serial_number=serial,
        ))
        user_row.daily_attempts -= 1
        user_row.snowflakes += 10

        bonus_money = 0
        if bonuses and bonuses.money_bonus > 0:
            bonus_money = int(10 * (1 + bonuses.money_bonus))
            user_row.balance += bonus_money

        await session.commit()
        await award_clan_score(session, user_row.id, "drop", 1)

        return {
            "ok": True,
            "card": {
                "id": card.id,
                "name": card.name,
                "rarity": card.rarity,
                "team": card.team,
                "year": card.year,
                "price": card.current_price,
                "image_url": f"/api/cards/{card.id}/image" if card.image_file_id else None,
                "max_supply": card.max_supply,
                "issued": card.issued,
            },
            "is_iw": is_iw,
            "is_cursed": is_cursed,
            "serial": serial,
            "bonus_money": bonus_money,
            "attempts_left": user_row.daily_attempts,
            "new_balance": user_row.balance,
            "snowflakes_gained": 10,
            "snowflakes": user_row.snowflakes,
        }


@router.post("/drop/x10")
async def drop_x10(user: User = Depends(get_current_user)):
    from backend.services.drop import Drop
    from backend.services.clan import award_clan_score, get_clan_bonuses, get_user_clan

    async with AsyncSessionLocal() as session:
        user_row = (await session.execute(
            select(User).where(User.id == user.id).with_for_update()
        )).scalar_one_or_none()
        if user_row is None:
            raise HTTPException(404, "User not found")

        if user_row.daily_attempts < 10:
            raise HTTPException(
                400,
                f"Нужно 10 попыток. У тебя {user_row.daily_attempts}.",
            )

        clan, _ = await get_user_clan(session, user_row.id)
        bonuses = get_clan_bonuses(clan.level, clan) if clan else None
        drop_bonus = bonuses.drop_bonus if bonuses else 0.0
        bonus_money = (
            int(10 * (1 + bonuses.money_bonus)) * 10
            if bonuses and bonuses.money_bonus > 0
            else 0
        )

        results = []
        total_value = 0

        for _ in range(10):
            card, is_iw, is_cursed = await Drop.drop_card_with_bonus(
                session,
                drop_bonus,
            )
            if card is None:
                raise HTTPException(500, "Нет карт в базе")

            serial = card.issued if card.max_supply is not None else None
            session.add(UserCard(
                user_id=user_row.id,
                card_id=card.id,
                is_iw=is_iw,
                is_cursed=is_cursed,
                acquired_price=card.current_price,
                serial_number=serial,
            ))
            results.append({
                "card": {
                    "id": card.id,
                    "name": card.name,
                    "rarity": card.rarity,
                    "team": card.team,
                    "year": card.year,
                    "price": card.current_price,
                    "image_url": (
                        f"/api/cards/{card.id}/image"
                        if card.image_file_id else None
                    ),
                    "max_supply": card.max_supply,
                    "issued": card.issued,
                },
                "is_iw": is_iw,
                "is_cursed": is_cursed,
                "serial": serial,
            })
            total_value += card.current_price

        user_row.daily_attempts -= 10
        user_row.snowflakes += 100
        user_row.balance += bonus_money
        await session.commit()
        await award_clan_score(session, user_row.id, "drop", 10)

        return {
            "ok": True,
            "cards": results,
            "total_value": total_value,
            "bonus_money": bonus_money,
            "attempts_left": user_row.daily_attempts,
            "new_balance": user_row.balance,
            "snowflakes_gained": 100,
            "snowflakes": user_row.snowflakes,
        }


class SellCardRequest(BaseModel):
    card_id: int


class GiftCardRequest(BaseModel):
    card_id: int
    username: str


@router.post("/card/sell")
async def sell_card(
    payload: SellCardRequest,
    user: User = Depends(get_current_user),
):
    async with AsyncSessionLocal() as session:
        user_card = (await session.execute(
            select(UserCard)
            .where(
                UserCard.user_id == user.id,
                UserCard.card_id == payload.card_id,
                UserCard.is_locked == False,
            )
            .limit(1)
        )).scalar_one_or_none()

        if user_card is None:
            raise HTTPException(404, "Карта не найдена")

        card = await session.get(Card, payload.card_id)
        if card is None:
            raise HTTPException(404, "Карта не найдена")

        if not card.is_sellable:
            raise HTTPException(400, "Эту карту нельзя продать")

        price = int(card.current_price * 0.9)

        await session.delete(user_card)

        user_row = await session.get(User, user.id)
        if user_row is None:
            raise HTTPException(404, "Юзер не найден")
        user_row.balance += price

        await session.commit()

        return {
            "ok": True,
            "card_name": card.name,
            "price": price,
            "new_balance": user_row.balance,
        }


@router.post("/card/gift")
async def gift_card(
    payload: GiftCardRequest,
    user: User = Depends(get_current_user),
):
    username = payload.username.lstrip("@").lower()

    if username == user.username_normalized:
        raise HTTPException(400, "Нельзя подарить себе")

    async with AsyncSessionLocal() as session:
        receiver = (await session.execute(
            select(User).where(User.username_normalized == username)
        )).scalar_one_or_none()

        if receiver is None:
            raise HTTPException(404, f"@{username} не найден")

        user_card = (await session.execute(
            select(UserCard)
            .where(
                UserCard.user_id == user.id,
                UserCard.card_id == payload.card_id,
                UserCard.is_locked == False,
            )
            .limit(1)
        )).scalar_one_or_none()

        if user_card is None:
            raise HTTPException(404, "Карта не найдена")

        card = await session.get(Card, payload.card_id)
        if card is None:
            raise HTTPException(404, "Карта не найдена")

        if not card.is_tradeable:
            raise HTTPException(400, "Эту карту нельзя передать")

        user_card.user_id = receiver.id
        await session.commit()

        return {
            "ok": True,
            "card_name": card.name,
            "receiver": receiver.username,
        }
