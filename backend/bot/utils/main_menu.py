"""Сборка текста инфо-панели главного меню (оптимизировано: 1 запрос вместо 5)."""

from datetime import date

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.core.constants import (
    CLAN_ROLE_EMOJI,
    MAIN_MENU_NEW_YEAR_GREETING,
    MAIN_MENU_TITLE,
)
from backend.db.models import Badge, Card, Clan, ClanMember, Friend, User, UserBadge, UserCard


async def build_main_menu_text(
    user: User,
    session: AsyncSession,
) -> str:
    """Собирает инфо-панель главного меню ОДНИМ запросом к БД."""

    # Подзапрос: количество карт
    cards_count_subq = (
        select(func.count(UserCard.id))
        .where(UserCard.user_id == user.id)
        .scalar_subquery()
    )

    # Подзапрос: сумма стоимости карт
    collection_value_subq = (
        select(func.sum(Card.current_price))
        .join(UserCard, UserCard.card_id == Card.id)
        .where(UserCard.user_id == user.id)
        .scalar_subquery()
    )

    # Подзапрос: количество друзей
    friends_count_subq = (
        select(func.count(Friend.id))
        .where(Friend.user_id == user.id)
        .scalar_subquery()
    )

    # Подзапрос: тег и уровень клана (берём только если активен)
    clan_tag_subq = (
        select(Clan.tag)
        .join(ClanMember, ClanMember.clan_id == Clan.id)
        .where(ClanMember.user_id == user.id, Clan.is_active == True)
        .limit(1)
        .scalar_subquery()
    )
    clan_level_subq = (
        select(Clan.level)
        .join(ClanMember, ClanMember.clan_id == Clan.id)
        .where(ClanMember.user_id == user.id, Clan.is_active == True)
        .limit(1)
        .scalar_subquery()
    )
    clan_role_subq = (
        select(ClanMember.role)
        .join(Clan, ClanMember.clan_id == Clan.id)
        .where(ClanMember.user_id == user.id, Clan.is_active == True)
        .limit(1)
        .scalar_subquery()
    )

    rows = (await session.execute(
        select(
            cards_count_subq.label("cards_count"),
            collection_value_subq.label("collection_value"),
            friends_count_subq.label("friends_count"),
            clan_tag_subq.label("clan_tag"),
            clan_level_subq.label("clan_level"),
            clan_role_subq.label("clan_role"),
            Badge.icon.label("badge_icon"),
        )
        .select_from(User)
        .where(User.id == user.id)
        .outerjoin(UserBadge, UserBadge.user_id == User.id)
        .outerjoin(Badge, Badge.id == UserBadge.badge_id)
    )).all()
    result = rows[0] if rows else None

    cards_count = result.cards_count if result and result.cards_count else 0
    collection_value = int(result.collection_value or 0) if result else 0
    friends_count = result.friends_count if result and result.friends_count else 0

    # Клан
    clan_line = ""
    if result and result.clan_tag:
        emoji = CLAN_ROLE_EMOJI.get(result.clan_role, "👤")
        clan_line = f"\n🏰 [{result.clan_tag}] · {emoji} ур.{result.clan_level}"

    # Ежедневка
    daily_status = "доступна"
    if user.last_daily_at is not None:
        if user.last_daily_at.date() == date.today():
            daily_status = "получена"

    badges_text = ""
    badge_icons = [row.badge_icon for row in rows if row.badge_icon]
    if badge_icons:
        badges_text = " " + "".join(badge_icons)

    # Текстовый титул
    title_line = ""
    if user.custom_title:
        title_line = f"\n{user.custom_title}"

    text = (
        f"{MAIN_MENU_TITLE}\n"
        f"{MAIN_MENU_NEW_YEAR_GREETING}\n\n"
        f"👤 <b>@{user.username}</b>{badges_text}{title_line}{clan_line}\n"
        f"💰 <b>{user.balance:,}</b>\n"
        f"🃏 <b>{cards_count}</b> карт · 💎 <b>{collection_value:,}</b>\n"
        f"⚔️ PvP: <b>{user.pvp_rating}</b> · 🔥 Стрик: <b>{user.daily_streak}</b>\n"
        f"👥 Друзей: <b>{friends_count}</b>\n"
        f"🎴 Попытки: <b>{user.daily_attempts}</b>\n"
        f"📅 Ежедневка: <b>{daily_status}</b>"
    )

    return text


async def build_main_menu_text_for(
    session: AsyncSession,
    telegram_id: int,
) -> tuple[str, User | None]:
    """Обёртка — сама находит юзера по telegram_id."""
    user = (await session.execute(
        select(User).where(User.telegram_id == telegram_id)
    )).scalar_one_or_none()

    if user is None:
        return "❌ Сначала /start", None

    text = await build_main_menu_text(user, session)
    return text, user
