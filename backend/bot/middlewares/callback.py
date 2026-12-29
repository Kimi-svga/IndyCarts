"""Fallback callback answer without duplicate Telegram requests."""

from typing import Any, Awaitable, Callable

from aiogram import BaseMiddleware
from aiogram.types import CallbackQuery, TelegramObject

from backend.bot.utils.stable import is_callback_answered, track_callback_answers
from backend.core.logger import setup_logger

logger = setup_logger()


class CallbackAnswerMiddleware(BaseMiddleware):
    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        if not isinstance(event, CallbackQuery):
            return await handler(event, data)

        with track_callback_answers():
            try:
                return await handler(event, data)
            finally:
                if not is_callback_answered(event):
                    try:
                        await event.answer()
                    except Exception as e:
                        logger.debug(f"callback answer fallback: {e}")
