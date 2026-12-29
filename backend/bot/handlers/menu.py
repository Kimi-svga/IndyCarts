"""Главное меню — единая точка входа и возврата."""

from aiogram import F, Router
from aiogram.types import CallbackQuery, Message
from sqlalchemy import select

from backend.bot.keyboards.main import MainMenu, get_main_menu
from backend.bot.utils.main_menu import build_main_menu_text
from backend.bot.utils.stable import safe_answer, safe_render
from backend.core.config import settings
from backend.db.models import User
from backend.db.session import AsyncSessionLocal

router = Router()


async def show_main_menu(
    target: Message | CallbackQuery,
    user: User | None = None,
) -> None:
    """Показывает главное меню."""
    async with AsyncSessionLocal() as session:
        if user is None:
            telegram_id = getattr(target.from_user, "id", None)
            if telegram_id is None:
                return

            user = (await session.execute(
                select(User).where(User.telegram_id == telegram_id)
            )).scalar_one_or_none()

        if user is None:
            if isinstance(target, CallbackQuery):
                await safe_answer(target, "❌ Сначала /start", show_alert=True)
            else:
                await target.answer("❌ Сначала /start")
            return

        text = await build_main_menu_text(user, session)
        is_owner = user.telegram_id in settings.OWNER_IDS
        markup = get_main_menu(is_owner=is_owner)

    if isinstance(target, CallbackQuery):
        await safe_render(target, text, markup)
    else:
        await target.answer(text, reply_markup=markup, parse_mode="HTML")


@router.callback_query(MainMenu.filter(F.action == "back"))
async def cb_back(query: CallbackQuery, main_user: User | None = None) -> None:
    """Возврат в главное меню."""
    await safe_answer(query)
    await show_main_menu(query, user=main_user)


@router.callback_query(MainMenu.filter(F.action == "plus"))
async def cb_plus_from_menu(query: CallbackQuery) -> None:
    """Открытие Indy+ из главного меню."""
    await safe_answer(query)
    from backend.bot.handlers.plus import _render_plus_menu
    await _render_plus_menu(query)


@router.callback_query(MainMenu.filter(F.action == "auction"))
async def cb_auction_from_menu(query: CallbackQuery) -> None:
    """Открытие аукциона из главного меню."""
    await safe_answer(query)
    from backend.bot.handlers.auction import cb_auction
    await cb_auction(query) 
