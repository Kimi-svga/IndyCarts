"""Надёжные функции с кэшированием (Fast First + Anti-Flicker)."""

import time
from typing import Any

from aiogram.exceptions import TelegramBadRequest
from aiogram.types import CallbackQuery, InlineKeyboardMarkup, InputMediaPhoto
from core.logger import setup_logger

logger = setup_logger()

# ─────────────────────────────────────────────
# КЭШ РЕНДЕРА (чтобы не дёргать Telegram зря)
# ─────────────────────────────────────────────
# Формат: {chat_id_message_id: (text_hash, markup_hash, timestamp)}
_RENDER_CACHE: dict[str, tuple[int, int, float]] = {}
_RENDER_TTL = 10.0  # секунд


def _hash_text(text: str) -> int:
    return hash(text)


def _hash_markup(markup: InlineKeyboardMarkup | None) -> int:
    if markup is None:
        return 0
    # Простой хэш от строки callback_data всех кнопок
    return hash(str(markup.model_dump()))


async def safe_answer(
    query: CallbackQuery,
    text: str | None = None,
    show_alert: bool = False,
) -> None:
    """
    Отвечает на callback.
    cache_time=300 — Telegram закэширует ответ на 5 минут,
    повторное нажатие будет мгновенным.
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
    Рендер сообщения с кэшем:
    - Если текст/клавиатура не изменились за последние 10 сек — ничего не делаем.
    - Если изменились — пробуем edit_text / edit_media.
    - Если edit не сработал — отправляем новое сообщение (без delete).
    """
    if query.message is None:
        return

    key = f"{query.message.chat.id}:{query.message.message_id}"
    now = time.time()

    text_hash = _hash_text(text)
    markup_hash = _hash_markup(markup)

    # Проверяем кэш
    cached = _RENDER_CACHE.get(key)
    if cached is not None:
        cached_text, cached_markup, cached_ts = cached
        if (
            cached_text == text_hash
            and cached_markup == markup_hash
            and (now - cached_ts) < _RENDER_TTL
        ):
            # Ничего не изменилось — выходим, не дёргаем Telegram
            logger.debug(f"safe_render: cache hit for {key}")
            return

    # Пытаемся редактировать
    edited = False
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
            edited = True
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
            edited = True

    except TelegramBadRequest as e:
        err = str(e).lower()
        if "message is not modified" in err:
            # Текст не изменился — считаем, что всё ок
            _RENDER_CACHE[key] = (text_hash, markup_hash, now)
            return
        logger.debug(f"safe_render edit failed: {e}")
    except Exception as e:
        logger.debug(f"safe_render edit error: {e}")

    # Если edit не сработал — отправляем новое сообщение (без delete!)
    if not edited:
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
            return

    # Обновляем кэш
    _RENDER_CACHE[key] = (text_hash, markup_hash, now)

    # Чистим старые записи (раз в 100 рендеров)
    if len(_RENDER_CACHE) > 1000:
        cutoff = now - _RENDER_TTL
        for k in list(_RENDER_CACHE.keys()):
            if _RENDER_CACHE[k][2] < cutoff:
                del _RENDER_CACHE[k]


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
