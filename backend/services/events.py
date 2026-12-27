"""Глобальные event-скидки и лимиты магазина."""

from sqlalchemy.ext.asyncio import AsyncSession

from backend.core.config import settings
from backend.db.models import EventSettings

EVENT_SETTINGS_ID = 1
_PERCENT_FIELDS = {
    "shop_discount_percent",
    "market_discount_percent",
    "plus_discount_percent",
}
_ALLOWED_FIELDS = _PERCENT_FIELDS | {"shop_attempts_limit"}


def _default_event_settings() -> EventSettings:
    return EventSettings(
        id=EVENT_SETTINGS_ID,
        shop_discount_percent=0,
        market_discount_percent=0,
        plus_discount_percent=0,
        shop_attempts_limit=settings.MAX_ATTEMPTS_PER_DAY,
    )


async def get_event_settings(session: AsyncSession) -> EventSettings:
    """Возвращает сохранённые настройки или базовые значения."""
    row = await session.get(EventSettings, EVENT_SETTINGS_ID)
    return row or _default_event_settings()


async def update_event_settings(
    session: AsyncSession,
    **changes: int,
) -> EventSettings:
    """Сохраняет singleton-строку event-настроек."""
    unknown = set(changes) - _ALLOWED_FIELDS
    if unknown:
        raise ValueError(f"Unknown event settings: {', '.join(sorted(unknown))}")

    for field in _PERCENT_FIELDS:
        if field in changes and not 0 <= changes[field] <= 100:
            raise ValueError(f"{field} must be between 0 and 100")

    if (
        "shop_attempts_limit" in changes
        and changes["shop_attempts_limit"] < settings.MAX_ATTEMPTS_PER_DAY
    ):
        raise ValueError(
            f"shop_attempts_limit must be at least {settings.MAX_ATTEMPTS_PER_DAY}"
        )

    row = await session.get(EventSettings, EVENT_SETTINGS_ID)
    if row is None:
        row = _default_event_settings()
    session.add(row)

    for field, value in changes.items():
        setattr(row, field, value)

    await session.commit()
    await session.refresh(row)
    return row


def apply_discount(price: int, percent: int, minimum: int = 0) -> int:
    """Применяет целочисленный процент скидки."""
    if price <= 0:
        return 0
    normalized = max(0, min(100, int(percent)))
    discounted = price * (100 - normalized) // 100
    return max(minimum, discounted)


def get_shop_attempts_limit(event: EventSettings) -> int:
    """Возвращает расширенный лимит, не ниже базового."""
    return max(
        settings.MAX_ATTEMPTS_PER_DAY,
        event.shop_attempts_limit or settings.MAX_ATTEMPTS_PER_DAY,
    )


def get_shop_attempt_cost(attempts: int, event: EventSettings) -> int:
    """Возвращает стоимость пакета попыток с учётом ивента."""
    return apply_discount(
        attempts * settings.SHOP_COIN_PER_ATTEMPT,
        event.shop_discount_percent,
    )


def get_market_price(price: int, event: EventSettings) -> int:
    """Возвращает цену карты с учётом ивента."""
    return apply_discount(price, event.market_discount_percent)
