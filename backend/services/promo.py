"""Промокоды: сроки действия и активация."""

import re
from datetime import datetime, timedelta, timezone
from html import escape

from sqlalchemy import select

from backend.db.models import Card, PromoActivation, PromoCode, User, UserCard

MSK = timezone(timedelta(hours=3))


class PromoError(Exception):
    """Ошибка активации промокода."""


def _utc_naive(value: datetime) -> datetime:
    if value.tzinfo is not None:
        return value.astimezone(timezone.utc).replace(tzinfo=None)
    return value


def parse_promo_expiry(value: str, now: datetime | None = None) -> datetime | None:
    """Преобразует срок из МСК или длительности в naive UTC."""
    text = value.strip().lower()
    if text in {"", "0", "-", "never", "без срока"}:
        return None

    current = _utc_naive(now or datetime.utcnow())
    duration = re.fullmatch(r"(\d+)\s*([hdчд])", text, re.IGNORECASE)
    if duration:
        amount = int(duration.group(1))
        unit = duration.group(2).lower()
        delta = timedelta(hours=amount) if unit in {"h", "ч"} else timedelta(days=amount)
        return current + delta

    for fmt in ("%d.%m.%Y %H:%M", "%d.%m.%Y"):
        try:
            local = datetime.strptime(text, fmt).replace(tzinfo=MSK)
            return local.astimezone(timezone.utc).replace(tzinfo=None)
        except ValueError:
            continue

    raise ValueError(
        "Формат: ДД.ММ.ГГГГ ЧЧ:ММ, 24ч, 7д или 0 = без срока"
    )


def format_promo_expiry_msk(value: datetime | None) -> str:
    """Форматирует UTC дату для отображения по МСК."""
    if value is None:
        return "без ограничения по времени"
    return _utc_naive(value).replace(tzinfo=timezone.utc).astimezone(MSK).strftime(
        "%d.%m.%Y %H:%M"
    )


def is_promo_expired(promo: PromoCode, now: datetime | None = None) -> bool:
    """Проверяет истёк ли срок действия промокода."""
    if promo.expires_at is None:
        return False
    return _utc_naive(promo.expires_at) <= _utc_naive(now or datetime.utcnow())


def build_new_year_promo_text(
    code: str,
    money: int,
    attempts: int,
    card_id: int | None,
    expires_at: datetime | None,
) -> str:
    """Собирает текст новогоднего push с промокодом."""
    reward = f"💰 +{money} монет · 🎴 +{attempts} попыток"
    if card_id:
        reward += " · 🎴 карта"
    expiry = format_promo_expiry_msk(expires_at)
    expiry_text = f"Действует до: {expiry} МСК" if expires_at else expiry
    return (
        "🎄 <b>С Новым годом!</b>\n\n"
        f"Промокод: <code>{escape(code)}</code>\n"
        f"{reward}\n"
        f"⏳ {expiry_text}\n\n"
        "Введи /promo или нажми кнопку активации."
    )


async def activate_promo(session, telegram_id: int, code: str) -> dict:
    """Активирует промокод и возвращает детали награды."""
    user = (await session.execute(
        select(User).where(User.telegram_id == telegram_id)
    )).scalar_one_or_none()
    if user is None:
        raise PromoError("❌ Сначала /start")

    promo = (await session.execute(
        select(PromoCode).where(
            PromoCode.code == code,
            PromoCode.is_active == True,
        )
    )).scalar_one_or_none()
    if promo is None:
        raise PromoError("❌ Промокод не найден")

    if is_promo_expired(promo):
        raise PromoError("❌ Срок действия промокода истёк")

    if promo.max_activations and promo.activations >= promo.max_activations:
        raise PromoError("❌ Промокод исчерпан")

    already = (await session.execute(
        select(PromoActivation).where(
            PromoActivation.promo_id == promo.id,
            PromoActivation.user_id == user.id,
        )
    )).scalar_one_or_none()
    if already is not None:
        raise PromoError("❌ Ты уже активировал")

    money = promo.reward_money
    attempts = promo.reward_attempts
    user.balance += money
    user.daily_attempts += attempts
    promo.activations += 1
    session.add(PromoActivation(promo_id=promo.id, user_id=user.id))

    card_name = None
    if promo.reward_card_id is not None:
        card = (await session.execute(
            select(Card).where(Card.id == promo.reward_card_id)
        )).scalar_one_or_none()
        if card is not None:
            session.add(UserCard(
                user_id=user.id,
                card_id=card.id,
                acquired_price=card.current_price,
            ))
            card_name = card.name

    await session.commit()
    return {"money": money, "attempts": attempts, "card_name": card_name}
