"""auction background tasks."""

import asyncio
from datetime import datetime
from sqlalchemy import select
from backend.bot_instance import bot
from backend.core.constants import AUCTION_COMMISSION, AUCTION_COMMISSION_PLUS
from backend.core.logger import setup_logger
from backend.db.models import Auction, User, UserCard
from backend.db.session import AsyncSessionLocal

logger = setup_logger()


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
