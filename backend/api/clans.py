"""API кланов, суточной нормы, кубка и управления кланом."""

from dataclasses import asdict
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import func, select

from backend.api.common import get_current_user
from backend.core.constants import (
    CLAN_BADGES, CLAN_BOOSTS, CLAN_UPGRADES, DEFAULT_CLAN_BADGE,
)
from backend.db.models import Clan, ClanMember, User, UserRacingProfile
from backend.db.session import AsyncSessionLocal
from backend.services.clan import (
    can_use_clan_badge,
    get_clan_bonuses,
    get_clan_members,
    get_user_clan,
)
from backend.services.clan_update import (
    buy_clan_boost,
    claim_daily_norm,
    get_cup_info,
    get_daily_norm,
    update_clan_settings,
    upgrade_clan,
)

router = APIRouter(prefix="/api", tags=["api"])


class ClanCreateRequest(BaseModel):
    name: str
    tag: str
    badge: str = DEFAULT_CLAN_BADGE


class ClanBadgeRequest(BaseModel):
    badge: str


class ClanJoinRequest(BaseModel):
    clan_id: int


class ClanSettingsRequest(BaseModel):
    name: str | None = None
    tag: str | None = None
    description: str | None = None
    is_open: bool | None = None
    badge: str | None = None


class ClanUpgradeRequest(BaseModel):
    upgrade_type: str


class ClanBoostRequest(BaseModel):
    boost_type: str


class ClanDepositRequest(BaseModel):
    amount: int


async def _clan_data(session, clan: Clan, user: User | None = None) -> dict:
    count = (await session.execute(
        select(func.count(ClanMember.id)).where(ClanMember.clan_id == clan.id)
    )).scalar() or 0
    owner = await session.get(User, clan.owner_id)
    bonuses = get_clan_bonuses(clan.level, clan)
    boost = None
    if clan.boost_type and clan.boost_ends_at:
        boost = {
            "type": clan.boost_type,
            "expires_at": clan.boost_ends_at.isoformat(),
            "active": clan.boost_ends_at > datetime.utcnow(),
        }
    return {
        "id": clan.id,
        "name": clan.name,
        "tag": clan.tag,
        "description": clan.description,
        "level": clan.level,
        "xp": clan.xp,
        "treasury": clan.treasury,
        "season_score": clan.weekly_score or 0,
        "members_count": count,
        "is_open": clan.is_open,
        "owner": owner.username if owner else "?",
        "badge": clan.badge,
        "is_owner": user is not None and clan.owner_id == user.id,
        "can_customize_badge": can_use_clan_badge(clan, user) if user else False,
        "upgrades": {
            "garage": clan.garage_level or 0,
            "aerodynamics": clan.aerodynamics_level or 0,
            "engine": clan.engine_level or 0,
        },
        "boost": boost,
        "bonuses": asdict(bonuses),
    }


@router.get("/clan/my")
async def clan_my(user: User = Depends(get_current_user)):
    async with AsyncSessionLocal() as session:
        clan, member = await get_user_clan(session, user.id)
        if clan is None or member is None or not clan.is_active:
            return {"clan": None, "role": None}
        data = await _clan_data(session, clan, user)
    return {"clan": data, "role": member.role}


@router.get("/clan/list")
async def clan_list(user: User = Depends(get_current_user)):
    async with AsyncSessionLocal() as session:
        clans = (await session.execute(
            select(Clan)
            .where(Clan.is_active == True)
            .order_by(Clan.weekly_score.desc(), Clan.xp.desc())
            .limit(30)
        )).scalars().all()
        result = [await _clan_data(session, clan, user) for clan in clans]
    return result


@router.get("/clan/config")
async def clan_config(user: User = Depends(get_current_user)):
    return {"upgrades": CLAN_UPGRADES, "boosts": CLAN_BOOSTS}


@router.get("/clan/{clan_id}/members")
async def clan_members(
    clan_id: int,
    user: User = Depends(get_current_user),
):
    async with AsyncSessionLocal() as session:
        clan = (await session.execute(
            select(Clan).where(Clan.id == clan_id, Clan.is_active == True)
        )).scalar_one_or_none()
        if clan is None:
            raise HTTPException(404, "Клан не найден")
        rows = await get_clan_members(session, clan.id)
        profiles = (await session.execute(
            select(UserRacingProfile).where(
                UserRacingProfile.user_id.in_([u.id for _, u in rows])
            )
        )).scalars().all() if rows else []
        profile_by_user = {profile.user_id: profile for profile in profiles}
        result = []
        clan_data = await _clan_data(session, clan, user)
        for member, member_user in rows:
            profile = profile_by_user.get(member_user.id)
            result.append({
                "user_id": member_user.id,
                "username": member_user.username,
                "first_name": member_user.first_name,
                "role": member.role,
                "contribution": member.contribution or 0,
                "joined_at": member.joined_at.isoformat() if member.joined_at else None,
                "bolide_level": profile.bolide_level if profile else 1,
                "pilot_level": profile.pilot_level if profile else 1,
                "power": (
                    profile.bolide_level + profile.pilot_level
                    if profile else 2
                ),
            })
    return {"clan": clan_data, "members": result}


@router.get("/clan/daily")
async def clan_daily(user: User = Depends(get_current_user)):
    async with AsyncSessionLocal() as session:
        data = await get_daily_norm(session, user.id)
        if data is None:
            raise HTTPException(403, "Ты не в активном клане")
    return data


@router.post("/clan/daily/claim")
async def clan_daily_claim(user: User = Depends(get_current_user)):
    async with AsyncSessionLocal() as session:
        user_row = await session.get(User, user.id)
        result = await claim_daily_norm(session, user_row.id)
        if not result.ok:
            raise HTTPException(400, result.reason)
    return result.data


@router.get("/clan/cup")
async def clan_cup(user: User = Depends(get_current_user)):
    async with AsyncSessionLocal() as session:
        return await get_cup_info(session)


@router.post("/clan/settings")
async def clan_settings(
    payload: ClanSettingsRequest,
    user: User = Depends(get_current_user),
):
    async with AsyncSessionLocal() as session:
        user_row = await session.get(User, user.id)
        result = await update_clan_settings(
            session,
            user_row,
            name=payload.name,
            tag=payload.tag,
            description=payload.description,
            is_open=payload.is_open,
            badge=payload.badge,
        )
        if not result.ok:
            raise HTTPException(400, result.reason)
    return {"ok": True}


@router.post("/clan/upgrades")
async def clan_upgrade(
    payload: ClanUpgradeRequest,
    user: User = Depends(get_current_user),
):
    async with AsyncSessionLocal() as session:
        user_row = await session.get(User, user.id)
        result = await upgrade_clan(session, user_row, payload.upgrade_type)
        if not result.ok:
            raise HTTPException(400, result.reason)
    return result.data


@router.post("/clan/boosts")
async def clan_boost(
    payload: ClanBoostRequest,
    user: User = Depends(get_current_user),
):
    async with AsyncSessionLocal() as session:
        user_row = await session.get(User, user.id)
        result = await buy_clan_boost(session, user_row, payload.boost_type)
        if not result.ok:
            raise HTTPException(400, result.reason)
    return result.data


@router.post("/clan/deposit")
async def clan_deposit(
    payload: ClanDepositRequest,
    user: User = Depends(get_current_user),
):
    from backend.services.clan import award_clan_score, deposit

    async with AsyncSessionLocal() as session:
        user_row = await session.get(User, user.id)
        result = await deposit(session, user_row, payload.amount)
        if not result.ok:
            raise HTTPException(400, result.reason)
        await award_clan_score(session, user_row.id, "deposit", payload.amount)
    return result.data


@router.post("/clan/create")
async def clan_create(
    payload: ClanCreateRequest,
    user: User = Depends(get_current_user),
):
    from backend.services.clan import create_clan

    async with AsyncSessionLocal() as session:
        user_row = await session.get(User, user.id)
        result = await create_clan(
            session,
            user_row,
            payload.name,
            payload.tag,
            None,
            badge=payload.badge,
        )
        if not result.ok:
            raise HTTPException(400, result.reason)
        return {"ok": True, "clan_id": result.clan_id}


@router.post("/clan/badge")
async def clan_change_badge(
    payload: ClanBadgeRequest,
    user: User = Depends(get_current_user),
):
    if payload.badge not in CLAN_BADGES:
        raise HTTPException(400, "Неизвестный значок клана")
    async with AsyncSessionLocal() as session:
        user_row = await session.get(User, user.id)
        member = (await session.execute(
            select(ClanMember).where(ClanMember.user_id == user_row.id)
        )).scalar_one_or_none()
        if member is None:
            raise HTTPException(403, "Ты не состоишь в клане")
        clan = (await session.execute(
            select(Clan).where(Clan.id == member.clan_id).with_for_update()
        )).scalar_one_or_none()
        if clan is None or clan.owner_id != user_row.id:
            raise HTTPException(403, "Только владелец клана может менять значок")
        if not can_use_clan_badge(clan, user_row):
            raise HTTPException(403, "Для значка нужен активный Indy+")
        clan.badge = payload.badge
        await session.commit()
    return {"ok": True, "badge": payload.badge}


@router.post("/clan/join")
async def clan_join(
    payload: ClanJoinRequest,
    user: User = Depends(get_current_user),
):
    from backend.services.clan import join_clan

    async with AsyncSessionLocal() as session:
        user_row = await session.get(User, user.id)
        result = await join_clan(session, user_row, payload.clan_id)
        if not result.ok:
            raise HTTPException(400, result.reason)
        return {"ok": True, "clan_id": result.clan_id}
