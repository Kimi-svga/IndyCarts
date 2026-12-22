"""Shared authentication and API utilities."""

import hashlib
import hmac
import json
import time
from pathlib import Path
from urllib.parse import parse_qsl
from fastapi import Header, HTTPException
from jose import JWTError, jwt
from sqlalchemy import select
from backend.core.config import settings
from backend.db.models import User
from backend.db.session import AsyncSessionLocal


JWT_SECRET = settings.WEBHOOK_SECRET
JWT_ALGO = "HS256"
JWT_TTL = 60 * 60 * 24 * 7

CACHE_DIR = Path("/tmp/indy_cards_cache")
CACHE_DIR.mkdir(parents=True, exist_ok=True)


def verify_init_data(init_data: str, bot_token: str) -> dict:
    parsed = dict(parse_qsl(init_data, keep_blank_values=True))
    received_hash = parsed.pop("hash", None)
    if not received_hash:
        raise ValueError("No hash in initData")

    data_check_string = "\n".join(
        f"{k}={v}" for k, v in sorted(parsed.items())
    )
    secret_key = hmac.new(
        b"WebAppData", bot_token.encode(), hashlib.sha256
    ).digest()
    expected_hash = hmac.new(
        secret_key, data_check_string.encode(), hashlib.sha256
    ).hexdigest()

    if not hmac.compare_digest(expected_hash, received_hash):
        raise ValueError("Invalid signature")

    auth_date = int(parsed.get("auth_date", 0))
    if time.time() - auth_date > 86400:
        raise ValueError("initData expired")

    user_json = parsed.get("user")
    if not user_json:
        raise ValueError("No user in initData")

    return json.loads(user_json)


async def get_current_user(
    authorization: str = Header(...),
) -> User:
    if not authorization.startswith("Bearer "):
        raise HTTPException(401, "Invalid auth header")

    token = authorization[7:]
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGO])
        telegram_id = int(payload["sub"])
    except (JWTError, KeyError, ValueError):
        raise HTTPException(401, "Invalid token")

    async with AsyncSessionLocal() as session:
        user = (await session.execute(
            select(User).where(User.telegram_id == telegram_id)
        )).scalar_one_or_none()

    if user is None:
        raise HTTPException(404, "User not found")

    return user
