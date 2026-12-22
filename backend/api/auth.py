"""auth API routes."""

import time
from fastapi import APIRouter, HTTPException
from jose import jwt
from pydantic import BaseModel
from backend.core.config import settings
from backend.api.common import JWT_ALGO, JWT_SECRET, JWT_TTL, verify_init_data

router = APIRouter(prefix="/api", tags=["api"])


class AuthRequest(BaseModel):
    init_data: str


class AuthResponse(BaseModel):
    token: str
    telegram_id: int
    username: str


@router.post("/auth/telegram", response_model=AuthResponse)
async def auth_telegram(payload: AuthRequest) -> AuthResponse:
    try:
        tg_user = verify_init_data(payload.init_data, settings.BOT_TOKEN)
    except ValueError as e:
        raise HTTPException(401, str(e))

    token = jwt.encode(
        {
            "sub": str(tg_user["id"]),
            "username": tg_user.get("username", ""),
            "exp": int(time.time()) + JWT_TTL,
        },
        JWT_SECRET,
        algorithm=JWT_ALGO,
    )

    return AuthResponse(
        token=token,
        telegram_id=tg_user["id"],
        username=tg_user.get("username", ""),
    )
