"""auction API routes."""

from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from backend.db.models import Card, User, UserCard
from backend.db.session import AsyncSessionLocal
from backend.api.common import get_current_user

router = APIRouter(prefix="/api", tags=["api"])


class AuctionBidRequest(BaseModel):
    lot_id: int
    amount: int


class AuctionBuyoutRequest(BaseModel):
    lot_id: int


@router.get("/auction/list")
async def auction_list(user: User = Depends(get_current_user)):
    from backend.db.models import Auction

    async with AsyncSessionLocal() as session:
        lots = (await session.execute(
            select(Auction).where(
                Auction.status == "active",
                Auction.ends_at > datetime.utcnow(),
            ).order_by(Auction.ends_at.asc()).limit(30)
        )).scalars().all()

        result = []
        for lot in lots:
            seller = await session.get(User, lot.seller_id)
            bidder = await session.get(User, lot.current_bidder_id) if lot.current_bidder_id else None

            uc = await session.get(UserCard, lot.user_card_id)
            card = await session.get(Card, uc.card_id) if uc else None

            if card is None:
                continue

            ends_in = int((lot.ends_at - datetime.utcnow()).total_seconds() / 60)

            result.append({
                "id": lot.id,
                "seller": seller.username if seller else "?",
                "card_id": card.id,
                "card_name": card.name,
                "rarity": card.rarity,
                "image_url": f"/api/cards/{card.id}/image" if card.image_file_id else None,
                "start_price": lot.start_price,
                "buyout_price": lot.buyout_price,
                "current_bid": lot.current_bid,
                "current_bidder": bidder.username if bidder else None,
                "bid_count": lot.bid_count,
                "ends_at": lot.ends_at.isoformat(),
                "ends_in_minutes": ends_in,
            })

    return result


@router.post("/auction/bid")
async def auction_bid(
    payload: AuctionBidRequest,
    user: User = Depends(get_current_user),
):
    from backend.db.models import Auction, AuctionBid

    async with AsyncSessionLocal() as session:
        lot = await session.get(Auction, payload.lot_id)
        if lot is None or lot.status != "active":
            raise HTTPException(404, "Лот не найден")

        if lot.seller_id == user.id:
            raise HTTPException(400, "Нельзя ставить на свой лот")

        min_bid = int(lot.current_bid * 1.05) if lot.current_bid else lot.start_price

        if payload.amount < min_bid:
            raise HTTPException(400, f"Минимум {min_bid:,}")

        if user.balance < payload.amount:
            raise HTTPException(400, f"Нужно {payload.amount:,}")

        if lot.current_bidder_id:
            prev = await session.get(User, lot.current_bidder_id)
            if prev:
                prev.balance += lot.current_bid

        user_row = await session.get(User, user.id)
        if user_row is None:
            raise HTTPException(404, "User not found")

        user_row.balance -= payload.amount
        lot.current_bid = payload.amount
        lot.current_bidder_id = user_row.id
        lot.bid_count += 1

        session.add(AuctionBid(
            auction_id=lot.id,
            bidder_id=user_row.id,
            amount=payload.amount,
        ))

        await session.commit()

    return {"ok": True, "amount": payload.amount}


@router.post("/auction/buyout")
async def auction_buyout(
    payload: AuctionBuyoutRequest,
    user: User = Depends(get_current_user),
):
    from backend.db.models import Auction

    async with AsyncSessionLocal() as session:
        lot = await session.get(Auction, payload.lot_id)
        if lot is None or lot.status != "active" or not lot.buyout_price:
            raise HTTPException(404, "Выкуп недоступен")

        if lot.seller_id == user.id:
            raise HTTPException(400, "Нельзя выкупить свой лот")

        user_row = await session.get(User, user.id)
        if user_row is None:
            raise HTTPException(404, "User not found")

        if user_row.balance < lot.buyout_price:
            raise HTTPException(400, f"Нужно {lot.buyout_price:,}")

        if lot.current_bidder_id:
            prev = await session.get(User, lot.current_bidder_id)
            if prev:
                prev.balance += lot.current_bid

        seller = await session.get(User, lot.seller_id)
        commission = 10.0
        fee = int(lot.buyout_price * commission / 100)

        user_row.balance -= lot.buyout_price
        if seller:
            seller.balance += lot.buyout_price - fee

        uc = await session.get(UserCard, lot.user_card_id)
        if uc:
            uc.user_id = user_row.id
            uc.is_locked = False

        lot.status = "sold"
        lot.sold_at = datetime.utcnow()

        await session.commit()

    return {"ok": True, "price": lot.buyout_price}
