"""API личного гаража, болида и пилота."""

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from backend.api.common import get_current_user
from backend.db.models import User
from backend.db.session import AsyncSessionLocal
from backend.services.clan_update import (
    get_racing_profile,
    select_racing_setup,
    upgrade_racing_part,
)

router = APIRouter(prefix="/api/garage", tags=["garage"])


class GarageUpgradeRequest(BaseModel):
    part: str


class GarageSelectRequest(BaseModel):
    bolide_id: str | None = None
    pilot_id: str | None = None


@router.get("")
async def garage_info(user: User = Depends(get_current_user)):
    async with AsyncSessionLocal() as session:
        return await get_racing_profile(session, user.id)


@router.post("/upgrade")
async def garage_upgrade(
    payload: GarageUpgradeRequest,
    user: User = Depends(get_current_user),
):
    async with AsyncSessionLocal() as session:
        user_row = await session.get(User, user.id)
        result = await upgrade_racing_part(session, user_row, payload.part)
        if not result.ok:
            raise HTTPException(400, result.reason)
    return result.data


@router.post("/select")
async def garage_select(
    payload: GarageSelectRequest,
    user: User = Depends(get_current_user),
):
    async with AsyncSessionLocal() as session:
        user_row = await session.get(User, user.id)
        result = await select_racing_setup(
            session,
            user_row,
            bolide_id=payload.bolide_id,
            pilot_id=payload.pilot_id,
        )
        if not result.ok:
            raise HTTPException(400, result.reason)
    return result.data
