"""Биржа: покупка карт у бота."""

from aiogram import F, Router
from aiogram.types import CallbackQuery
from aiogram.utils.keyboard import InlineKeyboardBuilder
from sqlalchemy import select, or_

from backend.bot.keyboards.main import MainMenu, get_back_menu
from backend.bot.utils.stable import safe_answer, safe_render
from backend.core.constants import RARITY_EMOJI, RARITY_NAMES
from backend.db.models import Card, User, UserCard
from backend.db.session import AsyncSessionLocal
from backend.services.economy import format_change, get_price_change
from backend.services.events import get_event_settings, get_market_price

router = Router()


def _market_filter():
    """Общий фильтр для биржи: только активные, продаваемые и не распроданные."""
    return (
        Card.is_active == True,
        Card.is_sellable == True,
        or_(Card.max_supply.is_(None), Card.issued < Card.max_supply),
    )


async def _get_market_cards(session) -> list:
    """Возвращает список карт для биржи."""
    return (await session.execute(
        select(Card)
        .where(*_market_filter())
        .order_by(Card.current_price.desc())
        .limit(10)
    )).scalars().all()


@router.callback_query(MainMenu.filter(F.action == "market"))
async def cb_market(query: CallbackQuery) -> None:
    """Открывает биржу."""
    await safe_answer(query)

    async with AsyncSessionLocal() as session:
        cards = await _get_market_cards(session)

    if not cards:
        await safe_render(query, "💹 <b>Биржа пуста</b>", get_back_menu())
        return

    await show_market_card(query, cards, 0)


async def show_market_card(query: CallbackQuery, cards: list, index: int) -> None:
    """Показывает карту на бирже."""
    if not cards or index < 0 or index >= len(cards):
        await safe_render(query, "❌ Карта не найдена", get_back_menu())
        return

    card = cards[index]
    emoji = RARITY_EMOJI.get(card.rarity, "⚪")

    async with AsyncSessionLocal() as session:
        change = await get_price_change(session, card.id, hours=24)
        event = await get_event_settings(session)
    change_text = format_change(change)
    price = get_market_price(card.current_price, event)
    discount = event.market_discount_percent
    price_label = f"{price:,}"
    if discount:
        price_label += f" (было {card.current_price:,})"

    limit_text = ""
    if card.max_supply is not None:
        left = card.max_supply - card.issued
        limit_text = f"\n📜 Тираж: <b>{card.issued}/{card.max_supply}</b> (осталось {left})"

    event_text = f"\n🎪 Ивент: <b>−{discount}%</b>" if discount else ""
    text = (
        f"💹 <b>#{card.id} {card.name}</b>\n"
        f"Редкость: {RARITY_NAMES[card.rarity]} {emoji}\n"
        f"Команда: {card.team or '—'}\n"
        f"Цена: <b>{price_label}</b> {change_text}{limit_text}{event_text}\n\n"
        f"Карта <b>{index + 1}</b> из <b>{len(cards)}</b>"
    )

    b = InlineKeyboardBuilder()
    if index > 0:
        b.button(text="⬅️", callback_data=f"mkt_{index - 1}")
    b.button(text=f"{index + 1}/{len(cards)}", callback_data="noop")
    if index < len(cards) - 1:
        b.button(text="➡️", callback_data=f"mkt_{index + 1}")
    b.button(text="💰 Купить", callback_data=f"buy_{card.id}")
    b.button(text="📊 Индекс", callback_data=f"idx_{card.id}")
    b.button(text="🔙 Назад", callback_data=MainMenu(action="back"))
    b.adjust(3, 1, 1, 1)

    await safe_render(query, text, b.as_markup(), photo_file_id=card.image_file_id)


@router.callback_query(F.data.startswith("mkt_"))
async def cb_market_nav(query: CallbackQuery) -> None:
    """Навигация по бирже."""
    await safe_answer(query)
    index = int(query.data.replace("mkt_", ""))

    async with AsyncSessionLocal() as session:
        cards = await _get_market_cards(session)

    await show_market_card(query, cards, index)


@router.callback_query(F.data.startswith("buy_"))
async def cb_buy(query: CallbackQuery) -> None:
    """Покупка карты."""
    await safe_answer(query)
    card_id = int(query.data.replace("buy_", ""))

    async with AsyncSessionLocal() as session:
        user = (await session.execute(
            select(User).where(User.telegram_id == query.from_user.id)
        )).scalar_one_or_none()

        # Блокируем карту, чтобы не было race condition
        card = (await session.execute(
            select(Card).where(Card.id == card_id).with_for_update()
        )).scalar_one_or_none()

        if user is None or card is None:
            await safe_answer(query, "❌ Не найдено", show_alert=True)
            return

        event = await get_event_settings(session)
        price = get_market_price(card.current_price, event)

        # Проверки
        if not card.is_active:
            await safe_answer(query, "❌ Карта неактивна", show_alert=True)
            return

        if not card.is_sellable:
            await safe_answer(query, "❌ Карта не продаётся", show_alert=True)
            return

        if card.max_supply is not None and card.issued >= card.max_supply:
            await safe_answer(query, "❌ Тираж закончился", show_alert=True)
            return

        if user.balance < price:
            await safe_answer(query, f"❌ Нужно {price:,} монет", show_alert=True)
            return

        # Покупка
        user.balance -= price
        card.issued += 1
        session.add(UserCard(
            user_id=user.id,
            card_id=card.id,
            acquired_price=price,
        ))
        await session.commit()
        card_name = card.name
        new_balance = user.balance

    await safe_answer(query, f"✅ Куплено: {card_name}\n💰 Баланс: {new_balance:,}", show_alert=True)
