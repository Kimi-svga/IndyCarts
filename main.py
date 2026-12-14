"""Точка входа. FastAPI + aiogram webhook + крон."""

import asyncio
import json
from contextlib import asynccontextmanager
from datetime import datetime, timedelta
from pathlib import Path

from aiogram import Dispatcher, types
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.utils.callback_answer import CallbackAnswerMiddleware
from fastapi import FastAPI, Request, Response
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import func, select

from bot.handlers import (
    admin, admin_badges, admin_bans, admin_broadcast, admin_cards, admin_titles, admin_tools,
    alt, auction, bank, cards, clan, craft, daily, dice, friends, group, help, market, menu, plus,
    profile, promo, pvp, rating, ref, roles, shop, start, stats,
    support, support_panel, trade, admin_winter, premium, admin_gems, 
)
from bot.middlewares.ban import BanMiddleware
from bot.middlewares.last_seen import LastSeenMiddleware
from bot.middlewares.logger import LoggingMiddleware
from bot.middlewares.user import UserMiddleware
from bot_instance import bot
from core.config import settings
from core.constants import (
    AUCTION_COMMISSION, AUCTION_COMMISSION_PLUS, PVP_SEASON_REWARDS,
)
from core.logger import setup_logger
from db.models import (
    Auction, Card, DailyStats, Loan, PlusReward, PvpBattle,
    PvpSeason, PvpStake, SeasonReward, Subscription, Ticket, User,
    UserCard, UserSeasonStat,
)
from db.session import AsyncSessionLocal, close_db, init_db

logger = setup_logger()

storage = MemoryStorage()
dp = Dispatcher(storage=storage)

# ─── MIDDLEWARE ───
dp.message.middleware(LoggingMiddleware())
dp.message.middleware(UserMiddleware())
dp.message.middleware(LastSeenMiddleware())
dp.message.middleware(BanMiddleware())

dp.callback_query.middleware(LoggingMiddleware())
dp.callback_query.middleware(UserMiddleware())
dp.callback_query.middleware(LastSeenMiddleware())
dp.callback_query.middleware(BanMiddleware())
dp.callback_query.middleware(CallbackAnswerMiddleware())

# ─── РОУТЕРЫ ───
for r in (
    start, profile, cards, daily, market, pvp,
    bank, rating, promo, admin, admin_bans, admin_tools,
    admin_broadcast, admin_cards, roles, shop, ref, stats,
    plus,
    support, support_panel, help,
    friends, trade, auction,
    menu,
    clan,
    dice,
    group,
    admin_titles,
    craft,
    admin_badges,
    alt,
    admin_winter, 
    premium, 
    admin_gems, 
):
    dp.include_router(r.router)


# ═════════════════════════════════════════════
# РЕЕСТР ФОНОВЫХ ЗАДАЧ
# ═════════════════════════════════════════════

class BackgroundTaskRegistry:
    """Отслеживает фоновые задачи и жёстко отменяет их при shutdown."""

    def __init__(self) -> None:
        self._tasks: set[asyncio.Task] = set()

    def spawn(self, coro, name: str = "task") -> asyncio.Task:
        task = asyncio.create_task(coro, name=name)
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)
        return task

    async def shutdown(self, timeout: float = 5.0) -> None:
        if not self._tasks:
            logger.info("📭 Нет активных задач")
            return

        logger.info(f"🛑 Отмена {len(self._tasks)} задач...")
        for task in self._tasks:
            task.cancel()

        done, pending = await asyncio.wait(
            self._tasks,
            timeout=timeout,
            return_when=asyncio.ALL_COMPLETED,
        )

        if pending:
            logger.warning(f"⚠️ Не завершились: {len(pending)}")
        else:
            logger.info(f"✅ Отменено: {len(done)}")


# ═════════════════════════════════════════════
# КРОН-ЗАДАЧИ
# ═════════════════════════════════════════════

async def cursed_cards_task() -> None:
    """Каждый час забирает 20 монет за проклятые карты."""
    while True:
        await asyncio.sleep(3600)
        try:
            async with AsyncSessionLocal() as session:
                cursed = (await session.execute(
                    select(UserCard).where(UserCard.is_cursed == True)
                )).scalars().all()

                if not cursed:
                    continue

                user_debts = {}
                for uc in cursed:
                    user_debts[uc.user_id] = user_debts.get(uc.user_id, 0) + 20

                for user_id, debt in user_debts.items():
                    user = await session.get(User, user_id)
                    if not user:
                        continue

                    if user.balance >= debt:
                        user.balance -= debt
                        for uc in cursed:
                            if uc.user_id == user_id:
                                uc.cursed_debt += 20
                    else:
                        for uc in cursed:
                            if uc.user_id == user_id:
                                await session.delete(uc)
                        try:
                            await bot.send_message(
                                user.telegram_id,
                                "💀 <b>Твои проклятые карты сгорели!</b>\n\n"
                                "У тебя не хватило монет, чтобы проклятие насытилось.",
                                parse_mode="HTML",
                            )
                        except Exception:
                            pass

                await session.commit()
                logger.info(f"👻 Проклятия списали монеты у {len(user_debts)} игроков.")
        except Exception as e:
            logger.error(f"cursed_cards: {e}")


async def save_prices_task() -> None:
    from db.models import PriceHistory
    while True:
        await asyncio.sleep(3600)
        try:
            async with AsyncSessionLocal() as session:
                cards_list = (await session.execute(select(Card))).scalars().all()
                for c in cards_list:
                    session.add(PriceHistory(card_id=c.id, price=c.current_price))
                await session.commit()
                logger.info(f"📊 История цен: {len(cards_list)}")
        except Exception as e:
            logger.error(f"История цен: {e}")


async def market_task() -> None:
    from services.economy import Economy
    while True:
        await asyncio.sleep(600)
        try:
            async with AsyncSessionLocal() as session:
                cards_list = (await session.execute(
                    select(Card).where(Card.current_price != Card.base_price)
                )).scalars().all()
                for c in cards_list:
                    c.current_price = Economy.decay_price(c.current_price, c.base_price)
                await session.commit()
                logger.info(f"⏰ Затухание: {len(cards_list)}")
        except Exception as e:
            logger.error(f"Затухание: {e}")


async def loan_check_task() -> None:
    from services.bank import apply_trust
    while True:
        await asyncio.sleep(3600)
        try:
            async with AsyncSessionLocal() as session:
                now = datetime.utcnow()

                to_overdue = (await session.execute(
                    select(Loan).where(Loan.status == "active", Loan.due_at < now)
                )).scalars().all()

                for loan in to_overdue:
                    loan.status = "overdue"
                    user = await session.get(User, loan.user_id)
                    if user:
                        apply_trust(user, "overdue")
                        try:
                            await bot.send_message(
                                user.telegram_id,
                                "⚠️ <b>ПРОСРОЧКА кредита!</b>\n\n3 дня на погашение, иначе дефолт.",
                                parse_mode="HTML",
                            )
                        except Exception:
                            pass

                to_default = (await session.execute(
                    select(Loan).where(
                        Loan.status == "overdue",
                        Loan.due_at < now - timedelta(days=3),
                    )
                )).scalars().all()

                for loan in to_default:
                    loan.status = "defaulted"
                    user = await session.get(User, loan.user_id)
                    if not user:
                        continue

                    cards_list = (await session.execute(
                        select(UserCard)
                        .where(UserCard.user_id == user.id)
                        .limit(settings.BANK_OVERDUE_CARDS_CONFISCATE)
                    )).scalars().all()
                    for c in cards_list:
                        await session.delete(c)

                    remaining = loan.total_due - loan.paid
                    user.balance -= remaining
                    user.pvp_blocked_until = now + timedelta(days=settings.BANK_PVP_BLOCK_DAYS)
                    apply_trust(user, "default")

                    try:
                        await bot.send_message(
                            user.telegram_id,
                            f"🚨 <b>ДЕФОЛТ!</b>\n\n"
                            f"Конфисковано: <b>{len(cards_list)}</b> карт\n"
                            f"PvP заблокирован на <b>{settings.BANK_PVP_BLOCK_DAYS} дней</b>.",
                            parse_mode="HTML",
                        )
                    except Exception:
                        pass

                await session.commit()
        except Exception as e:
            logger.error(f"Кредиты: {e}")


async def subscription_check_task() -> None:
    while True:
        await asyncio.sleep(6 * 3600)
        try:
            async with AsyncSessionLocal() as session:
                now = datetime.utcnow()
                expired = (await session.execute(
                    select(User).where(
                        User.plus_tier == "indy_plus",
                        User.plus_expires_at < now,
                    )
                )).scalars().all()

                for u in expired:
                    u.plus_tier = "free"
                    u.priority_support = False
                    sub = (await session.execute(
                        select(Subscription).where(Subscription.user_id == u.id)
                    )).scalar_one_or_none()
                    if sub:
                        sub.tier = "free"
                    try:
                        await bot.send_message(
                            u.telegram_id,
                            "💎 <b>Indy+ закончилась</b>\n\nПродлить: /plus",
                            parse_mode="HTML",
                        )
                    except Exception:
                        pass

                await session.commit()
                if expired:
                    logger.info(f"💎 Подписки истекли: {len(expired)}")
        except Exception as e:
            logger.error(f"subscription_check: {e}")


async def plus_monthly_rewards_task() -> None:
    while True:
        await asyncio.sleep(3600)
        now = datetime.utcnow()
        if now.day != 1 or now.hour != 0:
            continue
        month = now.strftime("%Y-%m")
        try:
            async with AsyncSessionLocal() as session:
                existing = (await session.execute(
                    select(PlusReward).where(PlusReward.month == month)
                )).scalar_one_or_none()
                if existing:
                    continue

                card = (await session.execute(
                    select(Card)
                    .where(Card.is_plus_only == True, Card.is_active == True)
                    .order_by(func.random()).limit(1)
                )).scalar_one_or_none()

                if card is None:
                    continue

                session.add(PlusReward(month=month, card_id=card.id, money=5000, attempts=10))

                subs = (await session.execute(
                    select(User).where(
                        User.plus_tier == "indy_plus",
                        User.plus_expires_at > now,
                    )
                )).scalars().all()

                for u in subs:
                    session.add(UserCard(user_id=u.id, card_id=card.id, acquired_price=0))
                    u.balance += 5000
                    u.daily_attempts += 10
                    try:
                        await bot.send_message(
                            u.telegram_id,
                            f"🎁 <b>Награда Indy+</b>\n\n"
                            f"🃏 {card.name}\n💰 +5000\n🎴 +10",
                            parse_mode="HTML",
                        )
                    except Exception:
                        pass

                await session.commit()
        except Exception as e:
            logger.error(f"plus_monthly: {e}")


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


async def auction_close_task() -> None:
    while True:
        await asyncio.sleep(300)
        try:
            async with AsyncSessionLocal() as session:
                now = datetime.utcnow()
                expired = (await session.execute(
                    select(Auction).where(
                        Auction.status == "active",
                        Auction.ends_at < now,
                    )
                )).scalars().all()

                for lot in expired:
                    if lot.current_bidder_id:
                        winner = await session.get(User, lot.current_bidder_id)
                        seller = await session.get(User, lot.seller_id)

                        commission = (
                            AUCTION_COMMISSION_PLUS
                            if seller.plus_tier == "indy_plus"
                            else AUCTION_COMMISSION
                        )
                        fee = int(lot.current_bid * commission / 100)
                        seller.balance += lot.current_bid - fee

                        uc = await session.get(UserCard, lot.user_card_id)
                        if uc:
                            uc.user_id = winner.id
                            uc.is_locked = False

                        lot.status = "sold"
                        lot.sold_at = now

                        try:
                            await bot.send_message(
                                winner.telegram_id,
                                f"🏆 <b>Ты выиграл лот #{lot.id}!</b>\n\nСтавка: <b>{lot.current_bid:,}</b>",
                                parse_mode="HTML",
                            )
                        except Exception:
                            pass
                        try:
                            await bot.send_message(
                                seller.telegram_id,
                                f"💰 <b>Лот #{lot.id} продан!</b>\n\nЦена: <b>{lot.current_bid:,}</b>\nКомиссия: <b>{fee:,}</b>",
                                parse_mode="HTML",
                            )
                        except Exception:
                            pass
                    else:
                        lot.status = "expired"
                        uc = await session.get(UserCard, lot.user_card_id)
                        if uc:
                            uc.is_locked = False

                await session.commit()
                if expired:
                    logger.info(f"🎯 Закрыто лотов: {len(expired)}")
        except Exception as e:
            logger.error(f"auction_close: {e}")


async def daily_stats_task() -> None:
    while True:
        await asyncio.sleep(3600)
        now = datetime.utcnow()
        if now.hour != 0:
            continue

        today = now.date()
        try:
            async with AsyncSessionLocal() as session:
                existing = (await session.execute(
                    select(DailyStats).where(DailyStats.date == today)
                )).scalar_one_or_none()
                if existing:
                    continue

                day_ago = now - timedelta(days=1)

                users_total = (await session.execute(select(func.count(User.id)))).scalar() or 0
                users_new = (await session.execute(
                    select(func.count(User.id)).where(User.created_at > day_ago)
                )).scalar() or 0
                money_total = (await session.execute(select(func.sum(User.balance)))).scalar() or 0
                cards_in_play = (await session.execute(select(func.count(UserCard.id)))).scalar() or 0
                pvp_battles = (await session.execute(
                    select(func.count(PvpBattle.id)).where(PvpBattle.created_at > day_ago)
                )).scalar() or 0
                plus_active = (await session.execute(
                    select(func.count(User.id)).where(
                        User.plus_tier == "indy_plus",
                        User.plus_expires_at > now,
                    )
                )).scalar() or 0

                session.add(DailyStats(
                    date=today,
                    users_total=users_total,
                    users_new=users_new,
                    money_total=money_total,
                    cards_in_play=cards_in_play,
                    pvp_battles=pvp_battles,
                    plus_active=plus_active,
                ))
                await session.commit()
                logger.info(f"📊 Daily stats за {today}")
        except Exception as e:
            logger.error(f"daily_stats: {e}")


async def ban_expire_task() -> None:
    while True:
        await asyncio.sleep(1800)
        try:
            async with AsyncSessionLocal() as session:
                now = datetime.utcnow()

                expired_users = (await session.execute(
                    select(User).where(
                        User.ban_level.in_(["ban", "mute"]),
                        User.ban_expires_at < now,
                        User.ban_expires_at.is_not(None),
                    )
                )).scalars().all()

                for u in expired_users:
                    u.ban_level = "none"
                    u.ban_expires_at = None

                if expired_users:
                    await session.commit()
                    logger.info(f"🔓 Баны истекли: {len(expired_users)}")
        except Exception as e:
            logger.error(f"ban_expire: {e}")


async def tickets_auto_close_task() -> None:
    while True:
        await asyncio.sleep(3600)
        try:
            async with AsyncSessionLocal() as session:
                cutoff = datetime.utcnow() - timedelta(hours=settings.SUPPORT_TICKET_AUTO_CLOSE_HOURS)

                stuck = (await session.execute(
                    select(Ticket).where(
                        Ticket.status.in_(["open", "pending"]),
                        Ticket.updated_at < cutoff,
                    )
                )).scalars().all()

                for t in stuck:
                    t.status = "closed"
                    t.closed_at = datetime.utcnow()

                await session.commit()
                if stuck:
                    logger.info(f"🎫 Авто-закрыто тикетов: {len(stuck)}")
        except Exception as e:
            logger.error(f"tickets_auto_close: {e}")


async def clan_invites_expire_task() -> None:
    from db.models import ClanInvite
    while True:
        await asyncio.sleep(3600)
        try:
            async with AsyncSessionLocal() as session:
                now = datetime.utcnow()
                expired = (await session.execute(
                    select(ClanInvite).where(
                        ClanInvite.status == "pending",
                        ClanInvite.expires_at < now,
                    )
                )).scalars().all()

                for inv in expired:
                    inv.status = "expired"
                    inv.resolved_at = now

                if expired:
                    await session.commit()
                    logger.info(f"📨 Приглашений протухло: {len(expired)}")
        except Exception as e:
            logger.error(f"clan_invites_expire: {e}")

async def clan_weekly_reset_task() -> None:
    """Раз в неделю сбрасывает weekly_score и выдаёт награды топ-10."""
    while True:
        await asyncio.sleep(3600)
        now = datetime.utcnow()
        if now.weekday() != 0 or now.hour != 0:
            continue

        try:
            async with AsyncSessionLocal() as session:
                top = (await session.execute(
                    select(Clan)
                    .where(Clan.is_active == True)
                    .order_by(Clan.weekly_score.desc())
                    .limit(10)
                )).scalars().all()

                if not top:
                    continue

                rewards = [
                    {"money": 500_000, "attempts": 20},
                    {"money": 300_000, "attempts": 15},
                    {"money": 150_000, "attempts": 10},
                    {"money": 50_000, "attempts": 5},
                    {"money": 50_000, "attempts": 5},
                    {"money": 25_000, "attempts": 3},
                    {"money": 25_000, "attempts": 3},
                    {"money": 25_000, "attempts": 3},
                    {"money": 25_000, "attempts": 3},
                    {"money": 25_000, "attempts": 3},
                ]

                for i, c in enumerate(top):
                    r = rewards[i] if i < len(rewards) else {"money": 10_000, "attempts": 1}

                    members = (await session.execute(
                        select(ClanMember).where(ClanMember.clan_id == c.id)
                    )).scalars().all()

                    for m in members:
                        user = await session.get(User, m.user_id)
                        if not user:
                            continue
                        user.balance += r["money"]
                        user.daily_attempts += r["attempts"]
                        try:
                            await bot.send_message(
                                user.telegram_id,
                                f"🏆 <b>Твой клан [{c.tag}] вошёл в топ-10!</b>\n\n"
                                f"Место: <b>#{i+1}</b>\n"
                                f"💰 +{r['money']:,} монет\n"
                                f"🎴 +{r['attempts']} попыток",
                                parse_mode="HTML",
                            )
                        except Exception:
                            pass

                    c.weekly_score = 0

                await session.commit()
                logger.info(f"🏆 Кубок конструкторов: награды выданы топ-10")

        except Exception as e:
            logger.error(f"clan_weekly_reset: {e}")

# ═════════════════════════════════════════════
# LIFESPAN
# ═════════════════════════════════════════════

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("🚀 Запуск Indy Carts v1.9.0 (Visual Merge)...")

    registry = BackgroundTaskRegistry()

    # ═══ БД ═══
    await init_db()

    # ═══ Cron-задачи ═══
    registry.spawn(save_prices_task(), name="save_prices")
    registry.spawn(market_task(), name="market")
    registry.spawn(loan_check_task(), name="loan_check")
    registry.spawn(subscription_check_task(), name="subscription_check")
    registry.spawn(plus_monthly_rewards_task(), name="plus_monthly")
    registry.spawn(pvp_season_task(), name="pvp_season")
    registry.spawn(pvp_timeout_task(), name="pvp_timeout")
    registry.spawn(auction_close_task(), name="auction_close")
    registry.spawn(daily_stats_task(), name="daily_stats")
    registry.spawn(ban_expire_task(), name="ban_expire")
    registry.spawn(tickets_auto_close_task(), name="tickets_auto_close")
    registry.spawn(clan_invites_expire_task(), name="clan_invites_expire")
    registry.spawn(cursed_cards_task(), name="cursed_cards") # 👈 ДОБАВИЛИ
    registry.spawn(clan_weekly_reset_task(), name="clan_weekly_reset")
    # ═══ Webhook ═══
    webhook_url = f"{settings.WEBHOOK_URL}/webhook"
    try:
        await bot.delete_webhook(drop_pending_updates=True)
    except Exception:
        pass

    await bot.set_webhook(
        url=webhook_url,
        secret_token=settings.WEBHOOK_SECRET,
        drop_pending_updates=True,
        allowed_updates=["message", "callback_query", "pre_checkout_query"],
    )
    logger.info(f"✅ Вебхук: {webhook_url}")

    yield

    # ═══ SHUTDOWN — жёсткий ═══
    logger.info("🛑 Shutdown начат...")
    await registry.shutdown(timeout=5.0)

    try:
        await bot.delete_webhook()
        logger.info("✅ Вебхук удалён")
    except Exception as e:
        logger.error(f"Вебхук: {e}")

    try:
        await bot.session.close()
        logger.info("✅ Bot session закрыта")
    except Exception as e:
        logger.error(f"Bot session: {e}")

    try:
        await close_db()
        logger.info("✅ DB закрыта")
    except Exception as e:
        logger.error(f"DB: {e}")

    logger.info("🛑 Остановлен полностью")


app = FastAPI(title="Indy Carts", version="1.9.0", lifespan=lifespan)


# ═════════════════════════════════════════════
# WEBHOOK (бот)
# ═════════════════════════════════════════════

@app.post("/webhook")
async def webhook(request: Request) -> Response:
    if request.headers.get("X-Telegram-Bot-Api-Secret-Token") != settings.WEBHOOK_SECRET:
        return Response(status_code=403)

    try:
        data = await request.json()
        update = types.Update.model_validate(data, context={"bot": bot})
        await dp.feed_update(bot, update)
    except Exception as e:
        logger.error(f"❌ Webhook: {e}")

    return Response(status_code=200)


@app.get("/health")
async def health() -> dict:
    try:
        info = await bot.get_webhook_info()
        me = await bot.get_me()
        return {
            "status": "ok",
            "version": "1.9.0",
            "bot": me.username,
            "webhook": info.url,
        }
    except Exception as e:
        return {"status": "error", "message": str(e)}


# ═════════════════════════════════════════════
# API (Visual Merge)
# ═════════════════════════════════════════════

from api import router as api_router

if not getattr(api_router, "_vm_attached", False):
    app.include_router(api_router)
    api_router._vm_attached = True
    logger.info("✅ API router подключён")
else:
    logger.warning("⚠️ API router уже подключён — пропуск")


# ═════════════════════════════════════════════
# FRONTEND (Visual Merge)
# ═════════════════════════════════════════════

FRONTEND_DIST = Path(__file__).parent / "frontend" / "dist"
if not FRONTEND_DIST.exists():
    FRONTEND_DIST = Path("/app/frontend/dist")

if FRONTEND_DIST.exists():
    logger.info(f"📱 Frontend: {FRONTEND_DIST}")

    assets_dir = FRONTEND_DIST / "assets"
    if assets_dir.exists():
        app.mount("/assets", StaticFiles(directory=assets_dir), name="assets")

    @app.get("/{full_path:path}")
    async def serve_spa(full_path: str):
        if full_path.startswith(("api/", "webhook", "health")):
            return Response(status_code=404)
        index = FRONTEND_DIST / "index.html"
        if index.exists():
            return FileResponse(index)
        return Response(status_code=404)

    @app.get("/")
    async def serve_root():
        return FileResponse(FRONTEND_DIST / "index.html")

else:
    logger.warning(f"⚠️ Frontend not built: {FRONTEND_DIST}")

    @app.get("/")
    async def root():
        return {"status": "ok", "service": "IndyCarts", "message": "Visual Merge not built yet"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=settings.PORT)
