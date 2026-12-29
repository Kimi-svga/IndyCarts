"""Middleware — периодически обновляет User.last_seen_at."""

from datetime import datetime, timedelta
from typing import Any, Awaitable, Callable

from aiogram import BaseMiddleware
from aiogram.types import TelegramObject
from sqlalchemy import update

from backend.core.logger import setup_logger
from backend.db.models import User
from backend.db.session import AsyncSessionLocal

logger = setup_logger("indycarts.last_seen")
LAST_SEEN_UPDATE_INTERVAL = timedelta(minutes=5)


class LastSeenMiddleware(BaseMiddleware):
    """Обновляет last_seen_at у User не чаще раза в 5 минут."""

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        main_user = data.get("main_user")
        if main_user is None:
            return await handler(event, data)

        now = datetime.utcnow()
        last_seen_at = getattr(main_user, "last_seen_at", None)
        if last_seen_at is not None and now - last_seen_at < LAST_SEEN_UPDATE_INTERVAL:
            return await handler(event, data)

        try:
            async with AsyncSessionLocal() as session:
                await session.execute(
                    update(User)
                    .where(User.id == main_user.id)
                    .values(last_seen_at=now)
                )
                await session.commit()
                main_user.last_seen_at = now
        except Exception as e:
            logger.error(f"last_seen: {e}")

        return await handler(event, data)
