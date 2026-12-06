"""Быстрый и надёжный рендер с защитой от флуд-контроля Telegram."""

import asyncio
from aiogram.exceptions import TelegramBadRequest, TelegramRetryAfter
from aiogram.types import CallbackQuery, InlineKeyboardMarkup, InputMediaPhoto
from core.logger import setup_logger

logger = setup_logger()


async def safe_answer(
    query: CallbackQuery,
    text: str | None = None,
    show_alert: bool = False,
) -> None:
    """
    Отвечает на callback.
    cache_time=300 — Telegram кэширует ответ на 5 минут,
    повторное нажатие на ту же кнопку будет мгновенным.
    """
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
    Рендер сообщения:
    - Только edit_text / edit_media (без delete + send).
    - Если текст не изменился — ничего не делает.
    - Если Telegram просит подождать (429) — ждёт и повторяет 1 раз.
    """
    if query.message is None:
        return

    # Проверяем: может, текст и клавиатура уже такие же?
    try:
        current_text = query.message.html_text
        if current_text == text and not photo_file_id:
            current_markup = query.message.reply_markup
            if current_markup and markup:
                if current_markup.model_dump() == markup.model_dump():
                    return  # Всё идентично, выходим.
    except Exception:
        pass

    try:
        if not photo_file_id:
            if query.message.photo:
                # Фото → текст
                await query.message.edit_caption(
                    caption=text,
                    reply_markup=markup,
                    parse_mode="HTML",
                )
            else:
                # Текст → текст
                await query.message.edit_text(
                    text=text,
                    reply_markup=markup,
                    parse_mode="HTML",
                )
        else:
            # Текст → фото или фото → фото
            await query.message.edit_media(
                media=InputMediaPhoto(
                    media=photo_file_id,
                    caption=text,
                    parse_mode="HTML",
                ),
                reply_markup=markup,
            )
        return

    except TelegramRetryAfter as e:
        # Telegram просит подождать (флуд-контроль)
        logger.warning(f"Flood control: waiting {e.retry_after}s")
        await asyncio.sleep(e.retry_after + 1)
        # Пробуем еще раз (один раз)
        try:
            if photo_file_id:
                await query.message.edit_media(
                    media=InputMediaPhoto(
                        media=photo_file_id,
                        caption=text,
                        parse_mode="HTML",
                    ),
                    reply_markup=markup,
                )
            else:
                await query.message.edit_text(
                    text=text,
                    reply_markup=markup,
                    parse_mode="HTML",
                )
        except Exception as retry_err:
            logger.debug(f"Retry failed: {retry_err}")
        return

    except TelegramBadRequest as e:
        err = str(e).lower()
        if "message is not modified" in err:
            return  # Текст не изменился, всё ок
        if "message to edit not found" in err or "message can't be edited" in err:
            # Сообщение слишком старое или удалено — отправим новое
            pass
        else:
            logger.debug(f"Edit failed: {e}")
    except Exception as e:
        logger.debug(f"Edit error: {e}")

    # Если редактирование невозможно — отправляем новое сообщение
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
