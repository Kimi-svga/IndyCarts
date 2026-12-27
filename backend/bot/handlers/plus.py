"""Indy+ подписка: меню, оплата звёздами, оплата монетами, ежедневный кейс."""

from datetime import datetime

from aiogram import F, Router
from aiogram.types import (
    CallbackQuery, LabeledPrice, Message,
    PreCheckoutQuery, SuccessfulPayment,
)
from aiogram.utils.keyboard import InlineKeyboardBuilder
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from backend.bot.keyboards.main import MainMenu, get_back_menu
from backend.bot.utils.stable import safe_answer, safe_render
from backend.core.config import settings
from backend.core.logger import setup_logger
from backend.db.models import Subscription, SubscriptionPayment, User, UserCard, Card
from backend.db.session import AsyncSessionLocal
from backend.services.plus import (
    PlusPlan,
    calculate_plus_expiration,
    get_plus_plan,
    parse_plus_stars_payload,
)
from backend.services.events import get_event_settings

router = Router()
logger = setup_logger()

PLUS_DURATION_DAYS = settings.PLUS_DURATION_DAYS


async def _get_plus_plans(
    session: AsyncSession,
) -> tuple[PlusPlan, PlusPlan, int]:
    event = await get_event_settings(session)
    discount = event.plus_discount_percent
    return (
        get_plus_plan(False, discount),
        get_plus_plan(True, discount),
        discount,
    )


# ─── Меню Indy+ ───

async def _render_plus_menu(query: CallbackQuery) -> None:
    """Рендерит экран Indy+."""
    async with AsyncSessionLocal() as session:
        user = (await session.execute(
            select(User).where(User.telegram_id == query.from_user.id)
        )).scalar_one_or_none()
        monthly_plan, annual_plan, event_discount = await _get_plus_plans(session)

    event_text = f"🎪 Ивент: −{event_discount}%\n\n" if event_discount else ""

    if user is None:
        await safe_render(query, "❌ Сначала /start", get_back_menu())
        return

    is_plus = (
        user.plus_tier == "indy_plus"
        and user.plus_expires_at
        and user.plus_expires_at > datetime.utcnow()
    )

    if is_plus:
        days_left = (user.plus_expires_at - datetime.utcnow()).days
        
        # Проверяем, брал ли он кейс сегодня
        today = datetime.utcnow().date()
        daily_claimed = user.last_plus_case_at and user.last_plus_case_at.date() == today
        daily_text = "✅ Получен сегодня" if daily_claimed else "🎁 Доступен!"

        text = (
            f"💎 <b>Indy+ активна</b>\n\n"
            f"{event_text}"
            f"📅 До: <b>{user.plus_expires_at.strftime('%d.%m.%Y')}</b>\n"
            f"⏳ Осталось: <b>{days_left} дней</b>\n\n"
            f"<b>Твои бонусы:</b>\n"
            f"🎴 +{settings.PLUS_BONUS_ATTEMPTS} попыток в день\n"
            f"❄️ +{settings.PLUS_DAILY_SNOWFLAKES_BONUS} снежинок в день\n"
            f"⚔️ ×{settings.PLUS_PVP_MULTIPLIER} к PvP-рейтингу\n"
            f"💰 Роялти {settings.PLUS_ROYALTY_PERCENT}%\n"
            f"🎯 Комиссия аукциона {settings.PLUS_AUCTION_COMMISSION}%\n"
            f"🍀 +10% к дропу редких\n"
            f"💬 Приоритетная поддержка\n"
            f"🏰 +10% к очкам клана в Кубке\n\n"
            f"🎁 <b>Ежедневный кейс:</b> {daily_text}"
        )
        b = InlineKeyboardBuilder()
        if not daily_claimed:
            b.button(text="🎁 Открыть ежедневный кейс", callback_data="plus_daily_case")
        
        b.button(text=f"💎 Месяц · {monthly_plan.price_stars} ⭐", callback_data="plus_buy_stars")
        b.button(text=f"💎 Год · {annual_plan.price_stars} ⭐", callback_data="plus_buy_stars_annual")
        b.button(text=f"🪙 Месяц · {monthly_plan.price_coins:,}", callback_data="plus_buy_coins")
        b.button(text=f"🪙 Год · {annual_plan.price_coins:,}", callback_data="plus_buy_coins_annual")
        b.button(text="🔙 Назад", callback_data=MainMenu(action="back"))
        b.adjust(1)
    else:
        text = (
            f"💎 <b>Indy+</b>\n\n"
            f"{event_text}"
            f"Подписка, которая поддерживает проект\n"
            f"и даёт тебе больше возможностей.\n\n"
            f"━━━━━━━━━━━━━━━━━━\n\n"
            f"<b>Что даёт Indy+:</b>\n\n"
            f"🎴 <b>+{settings.PLUS_BONUS_ATTEMPTS} попыток в день</b>\n"
            f"Итого {settings.PLUS_DAILY_ATTEMPTS} попыток вместо {settings.DAILY_ATTEMPTS}.\n\n"
            f"❄️ <b>+{settings.PLUS_DAILY_SNOWFLAKES_BONUS} снежинок в день</b>\n"
            f"Дополнительно к базовым 50 за ежедневный бонус.\n\n"
            f"⚔️ <b>×{settings.PLUS_PVP_MULTIPLIER} к PvP-рейтингу</b>\n"
            f"Побеждаешь — получаешь на 20% больше.\n"
            f"Проигрываешь — теряешь на 20% меньше.\n\n"
            f"💰 <b>Роялти {settings.PLUS_ROYALTY_PERCENT}% с авторских карт</b>\n"
            f"Вместо 5%. Когда Creator выйдет — почувствуешь.\n\n"
            f"🎯 <b>Комиссия аукциона {settings.PLUS_AUCTION_COMMISSION}%</b>\n"
            f"Вместо 10%. Продавать выгоднее в 2 раза.\n\n"
            f"🍀 <b>+10% к дропу редких карт</b>\n"
            f"Legendary, Limited — выпадают чаще.\n\n"
            f"🎁 <b>Ежедневный кейс с редкой картой</b>\n"
            f"Заходи каждый день и получай бонус.\n\n"
            f"🏰 <b>+10% к очкам клана</b>\n"
            f"Твоя команда быстрее качает Кубок Конструкторов.\n\n"
            f"🎁 <b>Эксклюзивная карта каждый месяц</b>\n"
            f"Только для подписчиков. Не купить за монеты.\n\n"
            f"💬 <b>Приоритетная поддержка</b>\n"
            f"Твои вопросы — первыми.\n\n"
            f"🎨 <b>Лимит Creator-карт: 10/мес</b>\n"
            f"Вместо 3. Больше творчества.\n\n"
            f"━━━━━━━━━━━━━━━━━━\n\n"
            f"<b>Цена:</b>\n"
            f"📆 Месяц: {monthly_plan.duration_days} дн. · {monthly_plan.price_stars} ⭐ / {monthly_plan.price_coins:,} монет\n"
            f"📆 Год: {annual_plan.duration_days} дн. · {annual_plan.price_stars} ⭐ / {annual_plan.price_coins:,} монет\n"
            f"💚 Скидка года: {settings.PLUS_ANNUAL_DISCOUNT_PERCENT}%\n\n"
            f"━━━━━━━━━━━━━━━━━━\n\n"
            f"💚 <i>Indy+ помогает оплачивать сервера\n"
            f"и разработку новых обновлений.\n"
            f"Спасибо, что поддерживаешь проект.</i>"
        )
        b = InlineKeyboardBuilder()
        b.button(text=f"⭐ Месяц · {monthly_plan.price_stars} звёзд", callback_data="plus_buy_stars")
        b.button(text=f"⭐ Год · {annual_plan.price_stars} звёзд", callback_data="plus_buy_stars_annual")
        b.button(text=f"🪙 Месяц · {monthly_plan.price_coins:,} монет", callback_data="plus_buy_coins")
        b.button(text=f"🪙 Год · {annual_plan.price_coins:,} монет", callback_data="plus_buy_coins_annual")
        b.button(text="🔙 Назад", callback_data=MainMenu(action="back"))
        b.adjust(1)

    await safe_render(query, text, b.as_markup())


@router.callback_query(F.data == "plus_menu")
async def cb_plus_menu(query: CallbackQuery) -> None:
    await safe_answer(query)
    await _render_plus_menu(query)


# ─── Ежедневный кейс ───

@router.callback_query(F.data == "plus_daily_case")
async def cb_plus_daily_case(query: CallbackQuery) -> None:
    await safe_answer(query)
    
    async with AsyncSessionLocal() as session:
        user = (await session.execute(
            select(User).where(User.telegram_id == query.from_user.id).with_for_update()
        )).scalar_one_or_none()
        
        if not user or user.plus_tier != "indy_plus":
            return await safe_answer(query, "❌ Только для Indy+", show_alert=True)
            
        today = datetime.utcnow().date()
        if user.last_plus_case_at and user.last_plus_case_at.date() == today:
            return await safe_answer(query, "⏳ Ты уже получал кейс сегодня", show_alert=True)
            
        # Выдаем случайную карту (например, из пула "Rare" и выше)
        card = (await session.execute(
            select(Card).where(Card.rarity.in_(["rare", "epic", "mythic", "legendary"]), Card.is_active == True).order_by(func.random()).limit(1)
        )).scalar_one_or_none()
        
        if not card:
            return await safe_answer(query, "❌ Нет доступных карт", show_alert=True)
            
        session.add(UserCard(user_id=user.id, card_id=card.id, acquired_price=0))
        user.last_plus_case_at = datetime.utcnow()
        await session.commit()
        
        card_name = card.name
        card_rarity = card.rarity
        card_image = card.image_file_id

    await safe_render(
        query,
        f"🎁 <b>Твой ежедневный кейс!</b>\n\n"
        f"Тебе выпала карта:\n"
        f"🃏 <b>{card_name}</b> ({card_rarity.capitalize()})",
        photo_file_id=card_image,
    )


# ─── Оплата звёздами ───

@router.callback_query(F.data == "plus_buy_stars")
async def cb_plus_buy_stars(query: CallbackQuery) -> None:
    await _buy_plus_stars(query, annual=False)


@router.callback_query(F.data == "plus_buy_stars_annual")
async def cb_plus_buy_stars_annual(query: CallbackQuery) -> None:
    await _buy_plus_stars(query, annual=True)


async def _buy_plus_stars(query: CallbackQuery, annual: bool) -> None:
    await safe_answer(query)

    async with AsyncSessionLocal() as session:
        user = (await session.execute(
            select(User).where(User.telegram_id == query.from_user.id)
        )).scalar_one_or_none()
        monthly_plan, annual_plan, _ = await _get_plus_plans(session)
        plan = annual_plan if annual else monthly_plan

    if user is None:
        await safe_answer(query, "❌ Сначала /start", show_alert=True)
        return

    payload = f"plus_stars_{user.id}{'_annual' if annual else ''}"

    await query.message.answer_invoice(
        title="💎 Indy+",
        description=f"Подписка Indy+ на {plan.duration_days} дней",
        payload=payload,
        provider_token="",           # ← ПУСТАЯ СТРОКА для цифровых товаров
        currency="XTR",              # ← XTR = Telegram Stars
        prices=[
            LabeledPrice(
                label=f"Indy+ на {plan.duration_days} дней",
                amount=plan.price_stars,
            ),
        ],
        start_parameter="plus_subscription",
    )


# ─── Pre-Checkout (10 секунд!) ───

@router.pre_checkout_query()
async def pre_checkout(query: PreCheckoutQuery) -> None:
    """Подтверждаем платёж. БЕЗ ЗАПРОСОВ К БД."""
    await query.answer(ok=True)


# ─── Успешная оплата ───

@router.message(F.successful_payment)
async def on_successful_payment(message: Message) -> None:
    payment: SuccessfulPayment = message.successful_payment

    payload = payment.invoice_payload
    if not payload.startswith("plus_stars_"):
        logger.warning(f"Неизвестный payload: {payload}")
        return

    try:
        user_id, annual = parse_plus_stars_payload(payload)
    except ValueError:
        logger.error(f"Невалидный payload: {payload}")
        return

    plan = get_plus_plan(annual)
    await _activate_plus(
        user_id=user_id,
        method="stars",
        stars_amount=payment.total_amount,
        duration_days=plan.duration_days,
        telegram_payment_id=payment.telegram_payment_charge_id,
        bot=message.bot,
        message=message,
    )


# ─── Оплата монетами ───

@router.callback_query(F.data == "plus_buy_coins")
async def cb_plus_buy_coins(query: CallbackQuery) -> None:
    await _buy_plus_coins(query, annual=False)


@router.callback_query(F.data == "plus_buy_coins_annual")
async def cb_plus_buy_coins_annual(query: CallbackQuery) -> None:
    await _buy_plus_coins(query, annual=True)


async def _buy_plus_coins(query: CallbackQuery, annual: bool) -> None:
    await safe_answer(query)

    async with AsyncSessionLocal() as session:
        monthly_plan, annual_plan, _ = await _get_plus_plans(session)
        plan = annual_plan if annual else monthly_plan
        user = (await session.execute(
            select(User).where(User.telegram_id == query.from_user.id).with_for_update()
        )).scalar_one_or_none()

        if user is None:
            return

        if user.balance < plan.price_coins:
            await safe_answer(
                query,
                f"❌ Нужно {plan.price_coins:,} монет. У тебя {user.balance:,}.",
                show_alert=True,
            )
            return

        user.balance -= plan.price_coins
        await session.commit()
        user_id = user.id

    await _activate_plus(
        user_id=user_id,
        method="coins",
        coins_amount=plan.price_coins,
        duration_days=plan.duration_days,
        bot=query.bot,
        callback=query,
    )


# ─── Активация ───

async def _activate_plus(
    user_id: int,
    method: str,
    bot,
    stars_amount: int = 0,
    coins_amount: int = 0,
    duration_days: int | None = None,
    telegram_payment_id: str | None = None,
    message: Message | None = None,
    callback: CallbackQuery | None = None,
) -> None:
    now = datetime.utcnow()

    async with AsyncSessionLocal() as session:
        user = (await session.execute(
            select(User).where(User.id == user_id)
        )).scalar_one_or_none()

        if user is None:
            logger.error(f"User {user_id} не найден")
            return

        new_expires = calculate_plus_expiration(
            user.plus_expires_at,
            now,
            duration_days or PLUS_DURATION_DAYS,
        )

        user.plus_tier = "indy_plus"
        user.plus_expires_at = new_expires
        user.priority_support = True

        sub = (await session.execute(
            select(Subscription).where(Subscription.user_id == user.id)
        )).scalar_one_or_none()

        if sub is None:
            session.add(Subscription(
                user_id=user.id,
                tier="indy_plus",
                started_at=now,
                expires_at=new_expires,
                payment_method=method,
                total_paid_stars=stars_amount,
                total_paid_coins=coins_amount,
            ))
        else:
            sub.tier = "indy_plus"
            sub.expires_at = new_expires
            sub.payment_method = method
            sub.renewals_count += 1
            sub.total_paid_stars += stars_amount
            sub.total_paid_coins += coins_amount

        session.add(SubscriptionPayment(
            user_id=user.id,
            method=method,
            amount=stars_amount or coins_amount,
            stars_amount=stars_amount or None,
            telegram_payment_id=telegram_payment_id,
            period_start=now,
            period_end=new_expires,
        ))

        await session.commit()

        user_tg = user.telegram_id
        expires_str = new_expires.strftime("%d.%m.%Y")

    success_text = (
        f"💎 <b>Спасибо за поддержку!</b>\n\n"
        f"Мы очень ценим твою заботу о проекте. "
        f"Indy+ активирована до <b>{expires_str}</b>.\n\n"
        f"Все бонусы уже работают: /plus"
    )

    if message is not None:
        await message.answer(success_text, parse_mode="HTML")
    elif callback is not None:
        await safe_render(callback, success_text, get_back_menu())
    else:
        try:
            await bot.send_message(user_tg, success_text, parse_mode="HTML")
        except Exception:
            pass

    logger.info(f"💎 Indy+ активирован: user_id={user_id}, method={method}")
