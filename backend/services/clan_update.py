"""Расширенная логика кланов, суточной нормы, кубка и гаража."""

import json
from dataclasses import dataclass
from datetime import datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.core.constants import (
    BOLIDE_BASE_UPGRADE_COST,
    BOLIDE_IDS,
    BOLIDE_MAX_LEVEL,
    CLAN_BADGES,
    CLAN_BOOSTS,
    CLAN_CUP_SEASON_DAYS,
    CLAN_DAILY_TASKS,
    CLAN_UPGRADES,
    PILOT_BASE_UPGRADE_COST,
    PILOT_MAX_LEVEL,
)
from backend.data.drivers import DRIVERS
from backend.db.models import (
    Clan,
    ClanCupSeason,
    ClanDailyProgress,
    ClanDailyReward,
    ClanLog,
    ClanMember,
    User,
    UserRacingProfile,
)


@dataclass
class ClanUpdateResult:
    ok: bool
    reason: str = ""
    data: dict | None = None


async def _get_membership(
    session: AsyncSession,
    user_id: int,
) -> tuple[Clan | None, ClanMember | None]:
    member = (await session.execute(
        select(ClanMember).where(ClanMember.user_id == user_id)
    )).scalar_one_or_none()
    if member is None:
        return None, None
    clan = await session.get(Clan, member.clan_id)
    return clan, member


async def _get_profile(
    session: AsyncSession,
    user_id: int,
) -> tuple[UserRacingProfile, bool]:
    profile = (await session.execute(
        select(UserRacingProfile).where(UserRacingProfile.user_id == user_id)
    )).scalar_one_or_none()
    if profile is not None:
        return profile, False
    profile = UserRacingProfile(user_id=user_id)
    session.add(profile)
    await session.flush()
    return profile, True


def _part_config(part: str) -> dict | None:
    if part == "bolide":
        return {
            "max_level": BOLIDE_MAX_LEVEL,
            "base_cost": BOLIDE_BASE_UPGRADE_COST,
            "level_attr": "bolide_level",
            "xp_attr": "bolide_xp",
        }
    if part == "pilot":
        return {
            "max_level": PILOT_MAX_LEVEL,
            "base_cost": PILOT_BASE_UPGRADE_COST,
            "level_attr": "pilot_level",
            "xp_attr": "pilot_xp",
        }
    return None


def _racing_profile_data(profile: UserRacingProfile) -> dict:
    pilot = DRIVERS.get(profile.pilot_id, {})
    bolide_cost = BOLIDE_BASE_UPGRADE_COST * profile.bolide_level
    pilot_cost = PILOT_BASE_UPGRADE_COST * profile.pilot_level
    return {
        "bolide": {
            "id": profile.bolide_id,
            "name": profile.bolide_id.upper(),
            "level": profile.bolide_level,
            "xp": profile.bolide_xp,
            "max_level": BOLIDE_MAX_LEVEL,
            "upgrade_cost": bolide_cost,
            "available_ids": list(BOLIDE_IDS),
        },
        "pilot": {
            "id": profile.pilot_id,
            "name": pilot.get("name", profile.pilot_id),
            "team": pilot.get("team"),
            "number": pilot.get("number"),
            "level": profile.pilot_level,
            "xp": profile.pilot_xp,
            "max_level": PILOT_MAX_LEVEL,
            "upgrade_cost": pilot_cost,
            "available_ids": list(DRIVERS),
        },
        "power": profile.bolide_level + profile.pilot_level,
    }


async def get_racing_profile(session: AsyncSession, user_id: int) -> dict:
    """Возвращает личный гараж и стоимость следующего upgrades."""
    profile, created = await _get_profile(session, user_id)
    if created:
        await session.commit()
    return _racing_profile_data(profile)


async def upgrade_racing_part(
    session: AsyncSession,
    user: User,
    part: str,
) -> ClanUpdateResult:
    """Прокачивает болид или пилота за казну клана или личные монеты."""
    config = _part_config(part)
    if config is None:
        return ClanUpdateResult(ok=False, reason="Неизвестная часть гаража")
    profile, _ = await _get_profile(session, user.id)
    level_attr = config["level_attr"]
    xp_attr = config["xp_attr"]
    level = getattr(profile, level_attr)
    if level >= config["max_level"]:
        return ClanUpdateResult(ok=False, reason="Максимальный уровень достигнут")
    cost = config["base_cost"] * level
    clan, member = await _get_membership(session, user.id)
    if clan is not None and member is not None and clan.is_active:
        if (clan.treasury or 0) < cost:
            return ClanUpdateResult(
                ok=False,
                reason=f"В казне нужно {cost:,} монет.",
            )
        clan.treasury -= cost
        payment = "clan_treasury"
    else:
        if (user.balance or 0) < cost:
            return ClanUpdateResult(
                ok=False,
                reason=f"Нужно {cost:,} монет. У тебя {(user.balance or 0):,}.",
            )
        user.balance -= cost
        payment = "personal"
    setattr(profile, level_attr, level + 1)
    setattr(profile, xp_attr, (getattr(profile, xp_attr) or 0) + cost)
    await session.commit()
    data = _racing_profile_data(profile)
    data["payment"] = payment
    return ClanUpdateResult(ok=True, data=data)


async def select_racing_setup(
    session: AsyncSession,
    user: User,
    bolide_id: str | None = None,
    pilot_id: str | None = None,
) -> ClanUpdateResult:
    """Выбирает доступный болид и пилота."""
    profile, _ = await _get_profile(session, user.id)
    if bolide_id is not None:
        bolide_id = bolide_id.lower()
        if bolide_id not in BOLIDE_IDS:
            return ClanUpdateResult(ok=False, reason="Неизвестный болид")
        profile.bolide_id = bolide_id
    if pilot_id is not None:
        pilot_id = pilot_id.lower()
        if pilot_id not in DRIVERS:
            return ClanUpdateResult(ok=False, reason="Неизвестный пилот")
        profile.pilot_id = pilot_id
    await session.commit()
    return ClanUpdateResult(ok=True, data=_racing_profile_data(profile))


def _clan_upgrade_level(clan: Clan, upgrade_type: str) -> int:
    return getattr(clan, f"{upgrade_type}_level", 0) or 0


def _clan_upgrade_cost(clan: Clan, upgrade_type: str) -> int:
    config = CLAN_UPGRADES[upgrade_type]
    return config["base_cost"] * (_clan_upgrade_level(clan, upgrade_type) + 1)


async def upgrade_clan(
    session: AsyncSession,
    actor: User,
    upgrade_type: str,
) -> ClanUpdateResult:
    """Покупает постоянное улучшение клана за казну."""
    if upgrade_type not in CLAN_UPGRADES:
        return ClanUpdateResult(ok=False, reason="Неизвестное улучшение")
    clan, member = await _get_membership(session, actor.id)
    if clan is None or member is None or not clan.is_active:
        return ClanUpdateResult(ok=False, reason="Ты не в активном клане")
    if member.role != "leader":
        return ClanUpdateResult(ok=False, reason="Только лидер покупает улучшения")
    config = CLAN_UPGRADES[upgrade_type]
    current = _clan_upgrade_level(clan, upgrade_type)
    if current >= config["max_level"]:
        return ClanUpdateResult(ok=False, reason="Максимальный уровень улучшения")
    cost = _clan_upgrade_cost(clan, upgrade_type)
    if (clan.treasury or 0) < cost:
        return ClanUpdateResult(
            ok=False,
            reason=f"В казне нужно {cost:,} монет.",
        )
    clan.treasury -= cost
    setattr(clan, f"{upgrade_type}_level", current + 1)
    session.add(ClanLog(
        clan_id=clan.id,
        user_id=actor.id,
        action="upgrade",
        amount=cost,
        note=f"{upgrade_type} → {current + 1}",
    ))
    await session.commit()
    return ClanUpdateResult(ok=True, data={
        "upgrade_type": upgrade_type,
        "level": current + 1,
        "cost": cost,
        "treasury": clan.treasury,
    })


async def buy_clan_boost(
    session: AsyncSession,
    actor: User,
    boost_type: str,
) -> ClanUpdateResult:
    """Покупает временный буст клана за казну."""
    if boost_type not in CLAN_BOOSTS:
        return ClanUpdateResult(ok=False, reason="Неизвестный буст")
    clan, member = await _get_membership(session, actor.id)
    if clan is None or member is None or not clan.is_active:
        return ClanUpdateResult(ok=False, reason="Ты не в активном клане")
    if member.role not in ("leader", "officer"):
        return ClanUpdateResult(ok=False, reason="Нет прав на покупку буста")
    config = CLAN_BOOSTS[boost_type]
    cost = config["cost"]
    if (clan.treasury or 0) < cost:
        return ClanUpdateResult(
            ok=False,
            reason=f"В казне нужно {cost:,} монет.",
        )
    clan.treasury -= cost
    clan.boost_type = boost_type
    clan.boost_ends_at = datetime.utcnow() + timedelta(
        days=config["duration_days"],
    )
    session.add(ClanLog(
        clan_id=clan.id,
        user_id=actor.id,
        action="boost",
        amount=cost,
        note=f"{boost_type} на {config['duration_days']} дней",
    ))
    await session.commit()
    return ClanUpdateResult(ok=True, data={
        "boost_type": boost_type,
        "cost": cost,
        "expires_at": clan.boost_ends_at.isoformat(),
        "treasury": clan.treasury,
    })


async def update_clan_settings(
    session: AsyncSession,
    actor: User,
    name: str | None = None,
    tag: str | None = None,
    description: str | None = None,
    is_open: bool | None = None,
    badge: str | None = None,
) -> ClanUpdateResult:
    """Изменяет настройки клана с проверками уникальности и прав."""
    clan, member = await _get_membership(session, actor.id)
    if clan is None or member is None or not clan.is_active:
        return ClanUpdateResult(ok=False, reason="Ты не в активном клане")
    if member.role != "leader":
        return ClanUpdateResult(ok=False, reason="Только лидер меняет настройки")

    if name is not None:
        name = name.strip()
        if not 3 <= len(name) <= 24:
            return ClanUpdateResult(ok=False, reason="Название: 3–24 символа")
        duplicate = (await session.execute(
            select(Clan).where(Clan.id != clan.id, Clan.name == name)
        )).scalar_one_or_none()
        if duplicate:
            return ClanUpdateResult(ok=False, reason="Название занято")
        clan.name = name
    if tag is not None:
        tag = tag.strip().upper()
        if not 2 <= len(tag) <= 4 or not tag.isalpha():
            return ClanUpdateResult(ok=False, reason="Тег: 2–4 буквы")
        duplicate = (await session.execute(
            select(Clan).where(Clan.id != clan.id, Clan.tag == tag)
        )).scalar_one_or_none()
        if duplicate:
            return ClanUpdateResult(ok=False, reason="Тег занят")
        clan.tag = tag
    if description is not None:
        clan.description = description.strip()[:200] or None
    if is_open is not None:
        clan.is_open = is_open
    if badge is not None:
        if badge not in CLAN_BADGES:
            return ClanUpdateResult(ok=False, reason="Неизвестный значок")
        from backend.services.clan import is_plus_active
        if clan.owner_id != actor.id or not is_plus_active(actor):
            return ClanUpdateResult(
                ok=False,
                reason="Для значка нужен активный Indy+ и статус владельца",
            )
        clan.badge = badge

    session.add(ClanLog(
        clan_id=clan.id,
        user_id=actor.id,
        action="settings",
        note="Настройки клана обновлены",
    ))
    await session.commit()
    return ClanUpdateResult(ok=True, data={"clan_id": clan.id})


async def _reset_daily_if_needed(
    session: AsyncSession,
    member: ClanMember,
    now: datetime,
) -> None:
    if member.last_daily_reset is None or member.last_daily_reset.date() < now.date():
        member.daily_score = 0
        member.last_daily_reset = now
        await session.flush()


async def _get_daily_progress(
    session: AsyncSession,
    member: ClanMember,
    task_key: str,
    day,
) -> ClanDailyProgress:
    progress = (await session.execute(
        select(ClanDailyProgress).where(
            ClanDailyProgress.member_id == member.id,
            ClanDailyProgress.day == day,
            ClanDailyProgress.task_key == task_key,
        )
    )).scalar_one_or_none()
    if progress is None:
        progress = ClanDailyProgress(
            member_id=member.id,
            day=day,
            task_key=task_key,
            progress=0,
            points=0,
        )
        session.add(progress)
        await session.flush()
    return progress


async def award_daily_task(
    session: AsyncSession,
    user_id: int,
    action: str,
    amount: int = 1,
) -> int:
    """Добавляет прогресс задачи с дневным лимитом и возвращает новые очки."""
    if amount <= 0:
        return 0
    task = CLAN_DAILY_TASKS.get(action)
    if task is None:
        return 0
    clan, member = await _get_membership(session, user_id)
    if clan is None or member is None or not clan.is_active:
        return 0
    now = datetime.utcnow()
    await _reset_daily_if_needed(session, member, now)
    progress = await _get_daily_progress(session, member, action, now.date())
    old_points = progress.points or 0
    new_progress = min(task["limit"], (progress.progress or 0) + amount)
    new_points = min(
        task["score"],
        (new_progress * task["score"]) // task["limit"],
    )
    delta = max(0, new_points - old_points)
    progress.progress = new_progress
    progress.points = new_points
    member.daily_score = (member.daily_score or 0) + delta
    reward = (await session.execute(
        select(ClanDailyReward).where(
            ClanDailyReward.user_id == user_id,
            ClanDailyReward.day == now.date(),
        )
    )).scalar_one_or_none()
    if reward is not None:
        clan.weekly_score = (clan.weekly_score or 0) + delta
    await session.commit()
    return delta


async def get_daily_norm(session: AsyncSession, user_id: int) -> dict | None:
    """Возвращает задачи, прогресс и статус заявки суточной нормы."""
    clan, member = await _get_membership(session, user_id)
    if clan is None or member is None or not clan.is_active:
        return None
    now = datetime.utcnow()
    await _reset_daily_if_needed(session, member, now)
    rows = (await session.execute(
        select(ClanDailyProgress).where(
            ClanDailyProgress.member_id == member.id,
            ClanDailyProgress.day == now.date(),
        )
    )).scalars().all()
    progress_by_task = {row.task_key: row for row in rows}
    reward = (await session.execute(
        select(ClanDailyReward).where(
            ClanDailyReward.user_id == user_id,
            ClanDailyReward.day == now.date(),
        )
    )).scalar_one_or_none()
    tasks = []
    for key, config in CLAN_DAILY_TASKS.items():
        progress = progress_by_task.get(key)
        current = progress.progress if progress else 0
        tasks.append({
            "key": key,
            "name": config["name"],
            "limit": config["limit"],
            "score": config["score"],
            "progress": current or 0,
            "points": progress.points if progress else 0,
            "completed": current >= config["limit"],
        })
    await session.commit()
    return {
        "daily_score": member.daily_score or 0,
        "claimed": reward is not None,
        "claimed_points": reward.points if reward else 0,
        "can_claim": (member.daily_score or 0) > 0 and reward is None,
        "tasks": tasks,
    }


async def claim_daily_norm(session: AsyncSession, user_id: int) -> ClanUpdateResult:
    """Переносит дневные очки в сезонный кубок один раз в сутки."""
    clan, member = await _get_membership(session, user_id)
    if clan is None or member is None or not clan.is_active:
        return ClanUpdateResult(ok=False, reason="Ты не в активном клане")
    now = datetime.utcnow()
    await _reset_daily_if_needed(session, member, now)
    reward = (await session.execute(
        select(ClanDailyReward).where(
            ClanDailyReward.user_id == user_id,
            ClanDailyReward.day == now.date(),
        )
    )).scalar_one_or_none()
    if reward is not None:
        return ClanUpdateResult(ok=False, reason="Норма уже получена сегодня")
    points = member.daily_score or 0
    if points <= 0:
        return ClanUpdateResult(ok=False, reason="Сначала выполни задачи")
    clan.weekly_score = (clan.weekly_score or 0) + points
    session.add(ClanDailyReward(
        member_id=member.id,
        user_id=user_id,
        day=now.date(),
        points=points,
    ))
    session.add(ClanLog(
        clan_id=clan.id,
        user_id=user_id,
        action="daily_claim",
        amount=points,
        note=f"Суточная норма {now.date().isoformat()}",
    ))
    await session.commit()
    return ClanUpdateResult(ok=True, data={
        "points": points,
        "clan_score": clan.weekly_score,
    })


async def get_current_cup_season(
    session: AsyncSession,
    now: datetime | None = None,
) -> ClanCupSeason:
    """Возвращает активный сезон кубка или создаёт новый."""
    now = now or datetime.utcnow()
    season = (await session.execute(
        select(ClanCupSeason)
        .where(ClanCupSeason.is_active == True)
        .order_by(ClanCupSeason.number.desc())
        .limit(1)
    )).scalar_one_or_none()
    if season is not None:
        return season
    last_number = (await session.execute(
        select(func.max(ClanCupSeason.number))
    )).scalar() or 0
    season = ClanCupSeason(
        number=last_number + 1,
        starts_at=now,
        ends_at=now + timedelta(days=CLAN_CUP_SEASON_DAYS),
        is_active=True,
        is_finished=False,
    )
    session.add(season)
    await session.commit()
    return season


async def get_cup_info(session: AsyncSession) -> dict:
    """Возвращает текущий сезон и топ кланов."""
    season = await get_current_cup_season(session)
    rows = (await session.execute(
        select(Clan, func.count(ClanMember.id))
        .outerjoin(ClanMember, ClanMember.clan_id == Clan.id)
        .where(Clan.is_active == True)
        .group_by(Clan.id)
        .order_by(Clan.weekly_score.desc(), Clan.xp.desc())
        .limit(10)
    )).all()
    top = []
    for index, (clan, members_count) in enumerate(rows, 1):
        top.append({
            "position": index,
            "id": clan.id,
            "name": clan.name,
            "tag": clan.tag,
            "score": clan.weekly_score or 0,
            "members_count": members_count,
        })
    return {
        "season": {
            "number": season.number,
            "starts_at": season.starts_at.isoformat(),
            "ends_at": season.ends_at.isoformat(),
            "days_left": max(0, (season.ends_at - datetime.utcnow()).days),
        },
        "top": top,
    }


async def finalize_cup_season(
    session: AsyncSession,
    season: ClanCupSeason,
) -> list[dict]:
    """Выдаёт награды топ-10, сбрасывает очки и открывает следующий сезон."""
    if season.is_finished or not season.is_active:
        return []
    now = datetime.utcnow()
    top = (await session.execute(
        select(Clan)
        .where(Clan.is_active == True, Clan.weekly_score > 0)
        .order_by(Clan.weekly_score.desc(), Clan.xp.desc())
        .limit(10)
    )).scalars().all()
    rewards = [
        {"money": 500_000, "attempts": 20},
        {"money": 300_000, "attempts": 15},
        {"money": 150_000, "attempts": 10},
        {"money": 50_000, "attempts": 5},
        {"money": 50_000, "attempts": 5},
        {"money": 25_000, "attempts": 3},
        {"money": 25_000, "attempts": 3},
        {"money": 25_000, "attempts": 3},
        {"money": 25_000, "attempts": 3},
        {"money": 25_000, "attempts": 3},
    ]
    snapshot = []
    notifications = []
    for index, clan in enumerate(top, 1):
        reward = rewards[index - 1]
        snapshot.append({
            "clan_id": clan.id,
            "tag": clan.tag,
            "name": clan.name,
            "score": clan.weekly_score or 0,
            "position": index,
        })
        members = (await session.execute(
            select(ClanMember, User)
            .join(User, ClanMember.user_id == User.id)
            .where(ClanMember.clan_id == clan.id)
        )).all()
        for member, user in members:
            user.balance = (user.balance or 0) + reward["money"]
            user.daily_attempts = (user.daily_attempts or 0) + reward["attempts"]
            notifications.append({
                "telegram_id": user.telegram_id,
                "text": (
                    f"🏆 Кубок конструкторов S{season.number}\n"
                    f"[{clan.tag}] {clan.name} — место #{index}\n"
                    f"💰 +{reward['money']:,} монет\n"
                    f"🎴 +{reward['attempts']} попыток"
                ),
            })
    all_clans = (await session.execute(
        select(Clan).where(Clan.is_active == True)
    )).scalars().all()
    for clan in all_clans:
        clan.weekly_score = 0
    season.top10_snapshot = json.dumps(snapshot, ensure_ascii=False)
    season.is_active = False
    season.is_finished = True
    session.add(ClanCupSeason(
        number=season.number + 1,
        starts_at=now,
        ends_at=now + timedelta(days=CLAN_CUP_SEASON_DAYS),
        is_active=True,
        is_finished=False,
    ))
    await session.commit()
    return notifications


async def grant_clan_level_up_rewards(
    session: AsyncSession,
    clan: Clan,
    old_level: int,
    new_level: int,
) -> list[dict]:
    """Начисляет участникам награды с учётом силы болида и пилота."""
    levels = max(1, new_level - old_level)
    members = (await session.execute(
        select(ClanMember, User)
        .join(User, ClanMember.user_id == User.id)
        .where(ClanMember.clan_id == clan.id)
    )).all()
    rewards = []
    for member, user in members:
        profile, _ = await _get_profile(session, user.id)
        power = profile.bolide_level + profile.pilot_level
        money = levels * (500 + power * 100)
        attempts = levels + power // 5
        user.balance = (user.balance or 0) + money
        user.daily_attempts = (user.daily_attempts or 0) + attempts
        rewards.append({
            "user_id": user.id,
            "telegram_id": user.telegram_id,
            "money": money,
            "attempts": attempts,
            "power": power,
        })
        session.add(ClanLog(
            clan_id=clan.id,
            user_id=user.id,
            action="level_up_reward",
            amount=money,
            note=f"Болид/pilot power: {power}",
        ))
    await session.flush()
    return rewards
