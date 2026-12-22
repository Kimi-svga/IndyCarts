"""cards background tasks."""

import asyncio
from sqlalchemy import select
from backend.bot_instance import bot
from backend.core.logger import setup_logger
from backend.db.models import Card, User, UserCard
from backend.db.session import AsyncSessionLocal

logger = setup_logger()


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
    from backend.db.models import PriceHistory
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
    from backend.services.economy import Economy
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
