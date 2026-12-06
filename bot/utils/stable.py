"""Быстрый и безопасный рендер (без удаления и с защитой от антифлуда)."""

from aiogram.exceptions import TelegramBadRequest
from aiogram.types import CallbackQuery, InlineKeyboardMarkup, InputMediaPhoto
from core.logger import setup_logger

logger = setup_logger()


async def safe_answer(
    query: CallbackQuery,
    text: str | None = None,
    show_alert: bool = False,
) -> None:
    """Отвечает на callback. cache_time=300 спасает от лагов при двойном клике."""
    try:
        await query.answer(text=text, show_alert=show_alert, cache_time=300)
    except Exception:
        pass


async def safe_render(
    query: CallbackQuery,
    text: str,
    markup: InlineKeyboardMarkup | None = None,
    photo_file_id: str | None = None,
) -> None:
    """
    Быстрый рендер:
    - Только edit_text / edit_media.
    - Никаких delete + send.
    - Если текст не изменился — ничего не делает.
    """
    if query.message is None:
        return

    # Проверяем: может, текст уже такой же?
    # Это спасает от "message is not modified" и лишних запросов.
    try:
        current_text = query.message.html_text
        if current_text == text and not photo_file_id:
            # Текст тот же. Проверяем клавиатуру.
            current_markup = query.message.reply_markup
            if current_markup and markup:
                if current_markup.model_dump() == markup.model_dump():
                    return  # Всё идентично, выходим.
    except Exception:
        pass

    try:
        if not photo_file_id:
            if query.message.photo:
                # Меняем фото на текст
                await query.message.edit_caption(
                    caption=text,
                    reply_markup=markup,
                    parse_mode="HTML"
                )
            else:
                # Меняем текст на текст
                await query.message.edit_text(
                    text=text,
                    reply_markup=markup,
                    parse_mode="HTML"
                )
        else:
            # Меняем на фото (из текста или из фото)
            await query.message.edit_media(
                media=InputMediaPhoto(
                    media=photo_file_id,
                    caption=text,
                    parse_mode="HTML"
                ),
                reply_markup=markup
            )
        return

    except TelegramBadRequest as e:
        err = str(e).lower()
        if "message is not modified" in err:
            return  # Текст не изменился, всё ок
        if "message to edit not found" in err or "message can't be edited" in err:
            # Сообщение слишком старое или удалено — отправляем новое
            pass
        else:
            logger.debug(f"Edit failed: {e}")
    except Exception as e:
        logger.debug(f"Edit error: {e}")

    # Если редактирование невозможно (сообщение старое/удалено) — шлем новое
    try:
        if photo_file_id:
            await query.message.answer_photo(
                photo_file_id,
                caption=text,
                reply_markup=markup,
                parse_mode="HTML"
            )
        else:
            await query.message.answer(
                text,
                reply_markup=markup,
                parse_mode="HTML"
            )
    except Exception as e:
        logger.error(f"safe_render fallback: {e}")


async def safe_send(
    bot,
    chat_id: int,
    text: str,
    markup: InlineKeyboardMarkup | None = None,
) -> bool:
    try:
        await bot.send_message(chat_id, text, reply_markup=markup, parse_mode="HTML")
        return True
    except Exception:
        return False
