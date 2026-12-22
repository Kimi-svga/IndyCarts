"""bank background tasks."""

import asyncio
from datetime import datetime, timedelta
from sqlalchemy import func, select
from backend.bot_instance import bot
from backend.core.config import settings
from backend.core.logger import setup_logger
from backend.db.models import Card, Loan, PlusReward, Subscription, User, UserCard
from backend.db.session import AsyncSessionLocal

logger = setup_logger()


async def loan_check_task() -> None:
    from backend.services.bank import apply_trust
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
