"""Реферальная система: ссылки, статистика, топ, тест."""

from aiogram import F, Router
from aiogram.types import CallbackQuery
from aiogram.utils.keyboard import InlineKeyboardBuilder
from sqlalchemy import func, select, desc

from backend.bot.keyboards.main import MainMenu
from backend.bot.utils.stable import safe_answer, safe_render
from backend.core.config import settings
from backend.core.constants import REFERRAL_BONUS_MONEY, REFERRAL_BONUS_ATTEMPTS
from backend.core.logger import setup_logger
from backend.db.models import Referral, User
from backend.db.session import AsyncSessionLocal

router = Router()
logger = setup_logger()


@router.callback_query(MainMenu.filter(F.action == "ref"))
async def cb_ref_menu(query: CallbackQuery) -> None:
    await safe_answer(query)
    bot_info = await query.bot.get_me()
    bot_username = bot_info.username

    async with AsyncSessionLocal() as session:
        user = (await session.execute(
            select(User).where(User.telegram_id == query.from_user.id)
        )).scalar_one_or_none()
        if user is None:
            return await safe_render(query, "❌ Сначала /start")

        refs_count = (await session.execute(
            select(func.count(Referral.id)).where(Referral.referrer_id == user.id)
        )).scalar() or 0

    link = f"https://t.me/{bot_username}?start=ref_{user.telegram_id}"

    text = (
        f"👥 <b>Реферальная программа</b>\n\n"
        f"Приглашай друзей — получай бонусы!\n\n"
        f"<b>Награды за друга (тебе и ему):</b>\n"
        f"💰 +{REFERRAL_BONUS_MONEY:,} монет\n"
        f"🎴 +{REFERRAL_BONUS_ATTEMPTS} попытки\n\n"
        f"<b>Твоя ссылка:</b>\n"
        f"<code>{link}</code>\n\n"
        f"👥 Приглашено: <b>{refs_count}</b>"
    )

    b = InlineKeyboardBuilder()
    b.button(text="📤 Поделиться", url=f"https://t.me/share/url?url={link}&text=Играй в Indy Carts!")
    b.button(text="🏆 Топ рефереров", callback_data="ref_top")
    b.button(text="🔙 Назад", callback_data=MainMenu(action="back"))
    
    # 🧪 Кнопка теста только для админов/владельцев
    if query.from_user.id in settings.OWNER_IDS or query.from_user.id in settings.ADMIN_IDS:
        b.button(text="🧪 Тест рефералки (админ)", callback_data="ref_test")
    
    b.adjust(1)
    await safe_render(query, text, b.as_markup())


@router.callback_query(F.data == "ref_top")
async def cb_ref_top(query: CallbackQuery) -> None:
    await safe_answer(query)
    async with AsyncSessionLocal() as session:
        top = (await session.execute(
            select(User).where(User.referral_count > 0).order_by(desc(User.referral_count)).limit(10)
        )).scalars().all()

    if not top:
        return await safe_render(query, "🏆 <b>Пока нет рефереров</b>", MainMenu(action="back").pack())

    medals = ["🥇", "🥈", "🥉", "4️⃣", "5️⃣", "6️⃣", "7️⃣", "8️⃣", "9️⃣", "🔟"]
    text = "🏆 <b>Топ-10 рефереров</b>\n\n"
    for i, u in enumerate(top):
        medal = medals[i] if i < len(medals) else f"{i+1}."
        text += f"{medal} @{u.username} — <b>{u.referral_count}</b> друзей\n"

    b = InlineKeyboardBuilder()
    b.button(text="🔙 Назад", callback_data=MainMenu(action="ref"))
    b.adjust(1)
    await safe_render(query, text, b.as_markup())


@router.callback_query(F.data == "ref_test")
async def cb_ref_test(query: CallbackQuery) -> None:
    """Тестовая проверка реферальной системы."""
    await safe_answer(query, "🧪 Тест запущен...", show_alert=True)
    
    if query.from_user.id not in settings.OWNER_IDS and query.from_user.id not in settings.ADMIN_IDS:
        return
    
    bot_info = await query.bot.get_me()
    test_link = f"https://t.me/{bot_info.username}?start=ref_{query.from_user.id}"
    
    async with AsyncSessionLocal() as session:
        # Проверяем, есть ли уже тестовый юзер
        test_user = (await session.execute(
            select(User).where(User.username_normalized == "test_ref_user")
        )).scalar_one_or_none()
        
        if test_user:
            await session.delete(test_user)
            await session.commit()
    
    text = (
        f"🧪 <b>Тест реферальной системы</b>\n\n"
        f"Твой ID: <code>{query.from_user.id}</code>\n"
        f"Твоя ссылка: <code>{test_link}</code>\n\n"
        f"<b>Что проверить:</b>\n"
        f"1. Открой ссылку с ДРУГОГО аккаунта.\n"
        f"2. Бот должен показать «Привет» и попросить ник.\n"
        f"3. После ввода ника ты (как реферер) должен получить уведомление и бонусы.\n\n"
        f"<b>Логи смотри в Render.</b>"
    )
    
    b = InlineKeyboardBuilder()
    b.button(text="🔙 Назад", callback_data=MainMenu(action="ref"))
    b.adjust(1)
    await safe_render(query, text, b.as_markup())
