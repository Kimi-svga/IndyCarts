"""pvp background tasks."""

import asyncio
import json
from datetime import datetime, timedelta
from sqlalchemy import select
from backend.bot_instance import bot
from backend.core.config import settings
from backend.core.constants import PVP_SEASON_REWARDS
from backend.core.logger import setup_logger
from backend.db.models import PvpBattle, PvpSeason, PvpStake, SeasonReward, User, UserCard, UserSeasonStat
from backend.db.session import AsyncSessionLocal

logger = setup_logger()


async def pvp_season_task() -> None:
    while True:
        await asyncio.sleep(3600)
        try:
            async with AsyncSessionLocal() as session:
                now = datetime.utcnow()

                season = (await session.execute(
                    select(PvpSeason).where(PvpSeason.is_active == True)
                )).scalar_one_or_none()

                if season is None:
                    session.add(PvpSeason(
                        number=1,
                        name="Сезон 1",
                        starts_at=now,
                        ends_at=now + timedelta(days=settings.PVP_SEASON_DAYS),
                        is_active=True,
                    ))
                    await session.commit()
                    logger.info("🏁 Создан первый сезон PvP")
                    continue

                if season.ends_at > now:
                    continue

                logger.info(f"🏁 Завершение сезона S{season.number}")

                top = (await session.execute(
                    select(User).order_by(User.pvp_rating.desc()).limit(10)
                )).scalars().all()

                snapshot = [
                    {"id": u.id, "username": u.username, "rating": u.pvp_rating}
                    for u in top
                ]
                season.top10_snapshot = json.dumps(snapshot, ensure_ascii=False)

                rewards_db = (await session.execute(
                    select(SeasonReward).where(SeasonReward.season_id == season.id)
                )).scalars().all()
                rewards_map = {r.position: r for r in rewards_db}

                for i, user in enumerate(top, 1):
                    r = rewards_map.get(i)
                    money = r.reward_money if r else PVP_SEASON_REWARDS.get(i, {}).get("money", 0)
                    attempts = r.reward_attempts if r else PVP_SEASON_REWARDS.get(i, {}).get("attempts", 0)
                    card_id = r.reward_card_id if r else None
                    title = r.title if r else PVP_SEASON_REWARDS.get(i, {}).get("title")

                    user.balance += money
                    user.daily_attempts += attempts

                    if card_id:
                        session.add(UserCard(user_id=user.id, card_id=card_id, acquired_price=0))

                    if title:
                        try:
                            titles = json.loads(user.season_titles or "[]")
                        except Exception:
                            titles = []
                        titles.append(f"{title} S{season.number}")
                        user.season_titles = json.dumps(titles, ensure_ascii=False)

                    if user.best_rank is None or i < user.best_rank:
                        user.best_rank = i
                    if user.best_rating is None or user.pvp_rating > user.best_rating:
                        user.best_rating = user.pvp_rating

                    user.seasons_played += 1

                    session.add(UserSeasonStat(
                        user_id=user.id,
                        season_id=season.id,
                        final_rank=i,
                        final_rating=user.pvp_rating,
                        reward_received=money,
                    ))

                    text = (
                        f"🏆 <b>Сезон S{season.number} завершён!</b>\n\n"
                        f"Твоё место: <b>#{i}</b>\n"
                        f"Рейтинг: <b>{user.pvp_rating}</b>\n\n"
                        f"💰 +{money:,} монет\n"
                        f"🎴 +{attempts} попыток"
                    )
                    if card_id:
                        text += "\n🃏 +эксклюзивная карта"
                    if title:
                        text += f"\n🏅 Титул: <b>{title} S{season.number}</b>"

                    try:
                        await bot.send_message(user.telegram_id, text, parse_mode="HTML")
                    except Exception:
                        pass

                all_users = (await session.execute(select(User))).scalars().all()
                for u in all_users:
                    u.pvp_rating = settings.PVP_SEASON_RESET_RATING
                    u.pvp_wins = 0
                    u.pvp_losses = 0

                season.is_active = False
                season.is_finished = True

                session.add(PvpSeason(
                    number=season.number + 1,
                    name=f"Сезон {season.number + 1}",
                    starts_at=now,
                    ends_at=now + timedelta(days=settings.PVP_SEASON_DAYS),
                    is_active=True,
                ))

                await session.commit()
                logger.info(f"🏁 S{season.number} завершён.")
        except Exception as e:
            logger.error(f"pvp_season: {e}")


async def pvp_timeout_task() -> None:
    while True:
        await asyncio.sleep(300)
        try:
            async with AsyncSessionLocal() as session:
                cutoff = datetime.utcnow() - timedelta(minutes=settings.PVP_TIMEOUT_MINUTES)

                stuck = (await session.execute(
                    select(PvpBattle).where(
                        PvpBattle.status == "pending",
                        PvpBattle.created_at < cutoff,
                    )
                )).scalars().all()

                for battle in stuck:
                    battle.status = "expired"
                    stakes = (await session.execute(
                        select(PvpStake).where(PvpStake.battle_id == battle.id)
                    )).scalars().all()
                    for stake in stakes:
                        uc = await session.get(UserCard, stake.user_card_id)
                        if uc:
                            uc.is_locked = False

                await session.commit()
                if stuck:
                    logger.info(f"⏰ Зависших боёв отменено: {len(stuck)}")
        except Exception as e:
            logger.error(f"pvp_timeout: {e}")
