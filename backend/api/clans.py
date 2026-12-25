"""clans API routes."""

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import func, select
from backend.db.models import User
from backend.db.session import AsyncSessionLocal
from backend.api.common import get_current_user
from backend.core.constants import CLAN_BADGES, DEFAULT_CLAN_BADGE
from backend.services.clan import can_use_clan_badge

router = APIRouter(prefix="/api", tags=["api"])


class ClanCreateRequest(BaseModel):
    name: str
    tag: str
    badge: str = DEFAULT_CLAN_BADGE


class ClanBadgeRequest(BaseModel):
    badge: str


class ClanJoinRequest(BaseModel):
    clan_id: int


@router.get("/clan/my")
async def clan_my(user: User = Depends(get_current_user)):
    from backend.db.models import Clan, ClanMember

    async with AsyncSessionLocal() as session:
        member = (await session.execute(
            select(ClanMember).where(ClanMember.user_id == user.id)
        )).scalar_one_or_none()

        if member is None:
            return {"clan": None, "role": None}

        clan = await session.get(Clan, member.clan_id)
        if clan is None:
            return {"clan": None, "role": None}

        count = (await session.execute(
            select(func.count(ClanMember.id)).where(ClanMember.clan_id == clan.id)
        )).scalar() or 0

        owner = await session.get(User, clan.owner_id)

    return {
        "clan": {
            "id": clan.id,
            "name": clan.name,
            "tag": clan.tag,
            "level": clan.level,
            "xp": clan.xp,
            "treasury": clan.treasury,
            "members_count": count,
            "is_open": clan.is_open,
            "owner": owner.username if owner else "?",
            "badge": clan.badge,
            "is_owner": clan.owner_id == user.id,
            "can_customize_badge": can_use_clan_badge(clan, user),
        },
        "role": member.role,
    }


@router.get("/clan/list")
async def clan_list(user: User = Depends(get_current_user)):
    from backend.db.models import Clan, ClanMember

    async with AsyncSessionLocal() as session:
        clans = (await session.execute(
            select(Clan).where(Clan.is_active == True).order_by(Clan.xp.desc()).limit(30)
        )).scalars().all()

        result = []
        for c in clans:
            count = (await session.execute(
                select(func.count(ClanMember.id)).where(ClanMember.clan_id == c.id)
            )).scalar() or 0
            owner = await session.get(User, c.owner_id)
            result.append({
                "id": c.id,
                "name": c.name,
                "tag": c.tag,
                "level": c.level,
                "xp": c.xp,
                "treasury": c.treasury,
                "members_count": count,
                "is_open": c.is_open,
                "owner": owner.username if owner else "?",
                "badge": c.badge,
            })

    return result


@router.post("/clan/create")
async def clan_create(
    payload: ClanCreateRequest,
    user: User = Depends(get_current_user),
):
    from backend.services.clan import create_clan

    async with AsyncSessionLocal() as session:
        user_row = await session.get(User, user.id)
        if user_row is None:
            raise HTTPException(404, "User not found")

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
    from backend.db.models import Clan, ClanMember

    if payload.badge not in CLAN_BADGES:
        raise HTTPException(400, "Неизвестный значок клана")

    async with AsyncSessionLocal() as session:
        user_row = await session.get(User, user.id)
        if user_row is None:
            raise HTTPException(404, "User not found")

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
        badge = clan.badge

    return {"ok": True, "badge": badge}


@router.post("/clan/join")
async def clan_join(
    payload: ClanJoinRequest,
    user: User = Depends(get_current_user),
):
    from backend.services.clan import join_clan

    async with AsyncSessionLocal() as session:
        user_row = await session.get(User, user.id)
        if user_row is None:
            raise HTTPException(404, "User not found")

        result = await join_clan(session, user_row, payload.clan_id)

        if not result.ok:
            raise HTTPException(400, result.reason)

        return {"ok": True, "clan_id": result.clan_id}
