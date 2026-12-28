"""health API routes."""

from time import perf_counter

from fastapi import APIRouter
from fastapi.responses import JSONResponse
from sqlalchemy import text

from backend.core.version import APP_VERSION
from backend.db.session import AsyncSessionLocal

router = APIRouter(prefix="/api", tags=["api"])


@router.get("/health")
async def api_health():
    started = perf_counter()
    try:
        async with AsyncSessionLocal() as session:
            await session.execute(text("SELECT 1"))
        database_status = "ok"
    except Exception:
        database_status = "error"

    database_latency = round((perf_counter() - started) * 1000, 1)
    payload = {
        "status": "ok" if database_status == "ok" else "degraded",
        "api": "v1",
        "service": "Visual Merge",
        "version": APP_VERSION,
        "database": {
            "status": database_status,
            "latency_ms": database_latency,
        },
    }
    if database_status == "error":
        return JSONResponse(status_code=503, content=payload)
    return payload
