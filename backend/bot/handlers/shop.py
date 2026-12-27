"""Магазин: попытки, премиум, гемы, зимний магазин."""

from datetime import date

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message, LabeledPrice
from aiogram.utils.keyboard import InlineKeyboardBuilder
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.bot.keyboards.main import MainMenu
from backend.bot.keyboards.shop import (
    ShopMenu, WinterShopMenu,
    get_shop_menu, get_attempts_menu, get_gems_menu, get_winter_shop_menu,
)
from backend.bot.keyboards.premium import PremiumMenu, get_premium_menu
from backend.bot.handlers.premium import PremiumState
from backend.bot.utils.stable import safe_answer, safe_render
from backend.core.config import settings
from backend.core.logger import setup_logger
from backend.db.models import EventSettings, User, PremiumShopItem, WinterShopItem, Card, UserCard
from backend.db.session import AsyncSessionLocal
from backend.services.events import (
    get_event_settings,
    get_shop_attempt_cost,
    get_shop_attempts_limit,
)

router = Router()
logger = setup_logger()


async def _attempts_context(
    session: AsyncSession,
) -> tuple[EventSettings, dict[int, int], int]:
    event = await get_event_settings(session)
    costs = {
        amount: get_shop_attempt_cost(amount, event)
        for amount in (2, 5, 10)
    }
    return event, costs, get_shop_attempts_limit(event)


# ═════════════════════════════════════════════
# ГЛАВНОЕ МЕНЮ МАГАЗИНА
# ═════════════════════════════════════════════

@router.callback_query(MainMenu.filter(F.action == "shop"))
async def cb_shop(query: CallbackQuery) -> None:
    await safe_answer(query)
    await safe_render(query, "🛒 <b>Магазин</b>\n\nВыбери категорию:", get_shop_menu())


@router.callback_query(ShopMenu.filter(F.action == "back_to_shop"))
async def cb_back_to_shop(query: CallbackQuery) -> None:
    await safe_answer(query)
    await safe_render(query, "🛒 <b>Магазин</b>\n\nВыбери категорию:", get_shop_menu())


# ═════════════════════════════════════════════
# ПОПЫТКИ ЗА МОНЕТЫ (ЛИМИТ 10 В ДЕНЬ)
# ═════════════════════════════════════════════

@router.callback_query(ShopMenu.filter(F.action == "attempts"))
async def cb_shop_attempts(query: CallbackQuery) -> None:
    await safe_answer(query)

    async with AsyncSessionLocal() as session:
        user = (await session.execute(
            select(User).where(User.telegram_id == query.from_user.id)
        )).scalar_one_or_none()
        event, costs, limit = await _attempts_context(session)

    bought = user.shop_attempts_today if user else 0
    left = max(0, limit - bought)
    discount = event.shop_discount_percent
    event_text = f"🎪 Ивент: <b>−{discount}%</b>\n" if discount else ""

    await safe_render(
        query,
        f"🎴 <b>Попытки за монеты</b>\n\n"
        f"Базовый курс: <b>{settings.SHOP_COIN_PER_ATTEMPT} монет / попытку</b>\n"
        f"{event_text}"
        f"⚠️ <b>Лимит: {limit} попыток в день</b>\n"
        f"Куплено сегодня: <b>{bought}</b> · Осталось: <b>{left}</b>\n\n"
        f"Выбери пакет:",
        get_attempts_menu(costs),
    )


@router.callback_query(ShopMenu.filter(F.action == "buy"))
async def cb_shop_buy(query: CallbackQuery, callback_data: ShopMenu) -> None:
    await safe_answer(query)
    attempts = callback_data.amount

    async with AsyncSessionLocal() as session:
        event, costs, limit = await _attempts_context(session)
        cost = get_shop_attempt_cost(attempts, event)
        user = (await session.execute(
            select(User).where(User.telegram_id == query.from_user.id).with_for_update()
        )).scalar_one_or_none()

        if user is None:
            return await safe_render(
                query,
                "❌ Сначала /start",
                get_attempts_menu(costs),
            )

        today = date.today()
        if user.last_shop_date != today:
            user.shop_attempts_today = 0
            user.last_shop_date = today

        if user.shop_attempts_today + attempts > limit:
            left = limit - user.shop_attempts_today
            return await safe_answer(
                query,
                f"❌ Лимит {limit} попыток в день.\n"
                f"Ты уже купил {user.shop_attempts_today}. Осталось: {max(0, left)}.",
                show_alert=True,
            )

        if user.balance < cost:
            return await safe_answer(query, f"❌ Нужно {cost} монет", show_alert=True)

        user.balance -= cost
        user.daily_attempts += attempts
        user.shop_attempts_today += attempts

        await session.commit()
        balance = user.balance
        total_attempts = user.daily_attempts
        bought_today = user.shop_attempts_today

    await safe_render(
        query,
        f"✅ <b>Куплено!</b>\n\n"
        f"🎴 +{attempts} попыток\n"
        f"💰 -{cost} монет\n\n"
        f"Осталось: <b>{balance}</b> монет\n"
        f"Попыток: <b>{total_attempts}</b>\n"
        f"Куплено сегодня: <b>{bought_today}/{limit}</b>",
        get_attempts_menu(costs),
    )


# ═════════════════════════════════════════════
# ПРЕМИУМ-МАГАЗИН (БЕЗ ЛИМИТА)
# ═════════════════════════════════════════════

@router.callback_query(ShopMenu.filter(F.action == "premium"))
async def cb_shop_premium(query: CallbackQuery) -> None:
    await safe_answer(query)
    async with AsyncSessionLocal() as session:
        user = (await session.execute(
            select(User).where(User.telegram_id == query.from_user.id)
        )).scalar_one_or_none()
        if not user:
            return await safe_render(query, "❌ Сначала /start", get_shop_menu())

        items = (await session.execute(
            select(PremiumShopItem).where(PremiumShopItem.is_active == True)
        )).scalars().all()
        gems = getattr(user, "indy_gems", 0)

    text = (
        f"💎 <b>Премиум-магазин</b>\n\n"
        f"Баланс: <b>{gems} 💎</b>\n\n"
        f"Здесь можно купить удобства и косметику.\n"
        f"<i>Без дневных лимитов.</i>"
    )
    await safe_render(query, text, get_premium_menu(items, gems))


@router.callback_query(ShopMenu.filter(F.action == "buy_gems"))
async def cb_buy_gems(query: CallbackQuery) -> None:
    await safe_answer(query)
    await safe_render(
        query,
        "💎 <b>Купить Indy Gems</b>\n\nВыбери пакет:",
        get_gems_menu(),
    )


@router.callback_query(F.data.startswith("gems:"))
async def cb_gems_package(query: CallbackQuery) -> None:
    await safe_answer(query)
    gems = int(query.data.split(":")[1])
    prices = {50: 40, 100: 75, 250: 175}
    stars = prices.get(gems, gems)

    payload = f"gems_{gems}_{query.from_user.id}"

    await query.message.answer_invoice(
        title=f"💎 {gems} Indy Gems",
        description=f"Покупка {gems} гемов для IndyCarts",
        payload=payload,
        provider_token="",
        currency="XTR",
        prices=[LabeledPrice(label=f"{gems} гемов", amount=stars)],
    )


@router.message(F.successful_payment)
async def on_gems_payment(message: Message) -> None:
    payment = message.successful_payment
    payload = payment.invoice_payload

    if not payload.startswith("gems_"):
        return

    _, gems_str, user_tg = payload.split("_")
    gems = int(gems_str)

    async with AsyncSessionLocal() as session:
        user = (await session.execute(
            select(User).where(User.telegram_id == int(user_tg))
        )).scalar_one_or_none()
        if user:
            user.indy_gems += gems
            await session.commit()
            await message.answer(f"✅ Тебе начислено {gems} 💎!")


# ═════════════════════════════════════════════
# ПОКУПКА В ПРЕМИУМ-МАГАЗИНЕ
# ═════════════════════════════════════════════

@router.callback_query(PremiumMenu.filter(F.action == "buy"))
async def cb_premium_buy(query: CallbackQuery, callback_data: PremiumMenu, state: FSMContext) -> None:
    await safe_answer(query)
    async with AsyncSessionLocal() as session:
        user = (await session.execute(
            select(User).where(User.telegram_id == query.from_user.id)
        )).scalar_one_or_none()
        if not user:
            return

        item = await session.get(PremiumShopItem, callback_data.item_id)
        if not item or not item.is_active:
            return await safe_answer(query, "❌ Товар не найден", show_alert=True)

        gems = getattr(user, "indy_gems", 0)
        if gems < item.price:
            return await safe_answer(query, f"❌ Нужно {item.price} гемов. У тебя {gems}.", show_alert=True)

        user.indy_gems = gems - item.price

        if item.item_type == "nickname":
            await session.commit()
            await state.set_state(PremiumState.waiting_nickname)
            
            # Кнопка "Отмена"
            b = InlineKeyboardBuilder()
            b.button(text="🔙 Отмена", callback_data=MainMenu(action="back"))
            b.adjust(1)
            
            return await safe_render(
                query,
                f"✏️ <b>Смена никнейма</b>\n\n"
                f"💎 Списано: <b>{item.price} гемов</b>\n"
                f"📜 Твой текущий ник: <code>@{user.username}</code>\n\n"
                f"Введи свой новый игровой ник (3–20 символов, латиница):",
                b.as_markup(),
            )

        elif item.item_type == "attempts":
            user.daily_attempts += item.amount
            await session.commit()
            return await safe_answer(query, f"✅ +{item.amount} попыток! (без лимита)", show_alert=True)

        elif item.item_type == "color":
            if not hasattr(user, "nick_color"):
                return await safe_answer(query, "❌ Функция цветного ника ещё в разработке", show_alert=True)
            user.nick_color = "gold"
            await session.commit()
            return await safe_answer(query, "✅ Цветной ник активирован!", show_alert=True)


# ═════════════════════════════════════════════
# ЗИМНИЙ МАГАЗИН
# ═════════════════════════════════════════════

@router.callback_query(ShopMenu.filter(F.action == "winter"))
async def cb_shop_winter(query: CallbackQuery) -> None:
    await safe_answer(query)
    async with AsyncSessionLocal() as session:
        user = (await session.execute(
            select(User).where(User.telegram_id == query.from_user.id)
        )).scalar_one_or_none()
        if not user:
            return await safe_render(query, "❌ Сначала /start", get_shop_menu())

        items = (await session.execute(
            select(WinterShopItem).where(WinterShopItem.is_active == True)
        )).scalars().all()
        snowflakes = user.snowflakes

    if not items:
        return await safe_render(
            query,
            f"🎄 <b>Зимний магазин</b>\n\n"
            f"Баланс: <b>{snowflakes} ❄️</b>\n\n"
            f"<i>Товаров пока нет. Загляни позже! ❄️</i>",
            get_winter_shop_menu([], snowflakes),
        )

    text = (
        f"🎄 <b>Зимний магазин</b>\n\n"
        f"Баланс: <b>{snowflakes} ❄️</b>\n\n"
        f"Обmeni снежинки на эксклюзивные награды!"
    )
    await safe_render(query, text, get_winter_shop_menu(items, snowflakes))


@router.callback_query(WinterShopMenu.filter(F.action == "buy"))
async def cb_winter_buy(query: CallbackQuery, callback_data: WinterShopMenu) -> None:
    await safe_answer(query)
    async with AsyncSessionLocal() as session:
        user = (await session.execute(
            select(User).where(User.telegram_id == query.from_user.id).with_for_update()
        )).scalar_one_or_none()
        if not user:
            return await safe_answer(query, "❌ Сначала /start", show_alert=True)

        item = await session.get(WinterShopItem, callback_data.item_id)
        if not item or not item.is_active:
            return await safe_answer(query, "❌ Товар не найден", show_alert=True)

        if user.snowflakes < item.price:
            return await safe_answer(
                query,
                f"❌ Нужно {item.price} снежинок. У тебя {user.snowflakes}.",
                show_alert=True,
            )

        user.snowflakes -= item.price

        if item.card_id:
            card = await session.get(Card, item.card_id)
            if card:
                session.add(UserCard(
                    user_id=user.id,
                    card_id=card.id,
                    acquired_price=0,
                ))

        await session.commit()
        remaining = user.snowflakes
        item_name = item.name

    await safe_render(
        query,
        f"✅ <b>Куплено!</b>\n\n"
        f"🎁 {item_name}\n"
        f"❄️ -{item.price} снежинок\n\n"
        f"Осталось: <b>{remaining} ❄️</b>",
        get_winter_shop_menu([], remaining),
    )
