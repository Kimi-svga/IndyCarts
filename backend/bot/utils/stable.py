"""Надёжные функции для работы с сообщениями и колбэками (Fast First)."""

from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar

from aiogram.exceptions import TelegramBadRequest
from aiogram.types import CallbackQuery, InlineKeyboardMarkup, InputMediaPhoto
from backend.core.logger import setup_logger

logger = setup_logger()

_answered_callback_ids: ContextVar[set[str] | None] = ContextVar(
    "indycarts_answered_callback_ids",
    default=None,
)


@contextmanager
def track_callback_answers() -> Iterator[None]:
    token = _answered_callback_ids.set(set())
    try:
        yield
    finally:
        _answered_callback_ids.reset(token)


def is_callback_answered(query: CallbackQuery) -> bool:
    answered = _answered_callback_ids.get()
    return answered is not None and query.id in answered


def _mark_callback_answered(query: CallbackQuery) -> None:
    answered = _answered_callback_ids.get()
    if answered is None:
        answered = set()
        _answered_callback_ids.set(answered)
    answered.add(query.id)


async def safe_answer(query: CallbackQuery, text: str | None = None, show_alert: bool = False) -> None:
    if is_callback_answered(query):
        return
    try:
        await query.answer(text=text, show_alert=show_alert)
    except Exception:
        return
    _mark_callback_answered(query)


async def _replace_message(
    query: CallbackQuery,
    text: str,
    markup: InlineKeyboardMarkup | None,
    photo_file_id: str | None,
) -> None:
    try:
        if photo_file_id:
            await query.message.answer_photo(
                photo_file_id,
                caption=text,
                reply_markup=markup,
                parse_mode="HTML",
            )
        else:
            await query.message.answer(
                text,
                reply_markup=markup,
                parse_mode="HTML",
            )
    except Exception as e:
        logger.error(f"safe_render (fallback): {e}")
        return

    try:
        await query.message.delete()
    except Exception as e:
        logger.debug(f"safe_render (old message delete): {e}")


async def safe_render(
    query: CallbackQuery,
    text: str,
    markup: InlineKeyboardMarkup | None = None,
    photo_file_id: str | None = None,
) -> None:
    message = query.message
    is_photo = bool(message.photo)

    try:
        if photo_file_id and is_photo:
            await message.edit_media(
                media=InputMediaPhoto(
                    media=photo_file_id,
                    caption=text,
                    parse_mode="HTML",
                ),
                reply_markup=markup,
            )
            return

        if not photo_file_id and not is_photo:
            await message.edit_text(
                text=text,
                reply_markup=markup,
                parse_mode="HTML",
            )
            return

        if not photo_file_id and is_photo and len(text) <= 1024:
            await message.edit_caption(
                caption=text,
                reply_markup=markup,
                parse_mode="HTML",
            )
            return
    except TelegramBadRequest as e:
        if "message is not modified" in str(e).lower():
            return
        logger.debug(f"Fast edit failed, using replacement: {e}")
    except Exception as e:
        logger.debug(f"Fast edit error, using replacement: {e}")

    await _replace_message(query, text, markup, photo_file_id)


async def safe_send(bot, chat_id: int, text: str, markup: InlineKeyboardMarkup | None = None) -> bool:
    try:
        await bot.send_message(chat_id, text, reply_markup=markup, parse_mode="HTML")
        return True
    except Exception:
        return False
