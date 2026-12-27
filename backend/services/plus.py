from dataclasses import dataclass
from datetime import datetime, timedelta

from backend.core.config import settings
from backend.services.events import apply_discount


@dataclass(frozen=True)
class PlusPlan:
    annual: bool
    duration_days: int
    price_stars: int
    price_coins: int


def get_plus_plan(
    annual: bool = False,
    discount_percent: int = 0,
) -> PlusPlan:
    if annual:
        base_stars = settings.PLUS_ANNUAL_PRICE_STARS
        base_coins = settings.PLUS_ANNUAL_PRICE_COINS
        duration_days = settings.PLUS_ANNUAL_DURATION_DAYS
    else:
        base_stars = settings.PLUS_PRICE_STARS
        base_coins = settings.PLUS_PRICE_COINS
        duration_days = settings.PLUS_DURATION_DAYS

    return PlusPlan(
        annual=annual,
        duration_days=duration_days,
        price_stars=apply_discount(base_stars, discount_percent, minimum=1),
        price_coins=apply_discount(base_coins, discount_percent),
    )


def parse_plus_stars_payload(payload: str) -> tuple[int, bool]:
    annual = payload.endswith("_annual")
    normalized = payload.removesuffix("_annual")
    prefix = "plus_stars_"
    if not normalized.startswith(prefix):
        raise ValueError("Unknown Indy+ payment payload")
    return int(normalized[len(prefix):]), annual


def calculate_plus_expiration(
    current: datetime | None,
    now: datetime,
    duration_days: int,
) -> datetime:
    starts_from = current if current is not None and current > now else now
    return starts_from + timedelta(days=duration_days)


def is_plus_active(
    tier: str,
    expires_at: datetime | None,
    now: datetime | None = None,
) -> bool:
    current_time = now if now is not None else datetime.utcnow()
    return bool(tier == "indy_plus" and expires_at and expires_at > current_time)


def calculate_daily_snowflakes(
    base_reward: int,
    tier: str,
    expires_at: datetime | None,
    now: datetime | None = None,
) -> int:
    bonus = (
        settings.PLUS_DAILY_SNOWFLAKES_BONUS
        if is_plus_active(tier, expires_at, now)
        else 0
    )
    return base_reward + bonus
