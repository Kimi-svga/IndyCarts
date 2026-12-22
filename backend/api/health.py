"""health API routes."""

from fastapi import APIRouter

router = APIRouter(prefix="/api", tags=["api"])


@router.get("/health")
async def api_health():
    return {
        "status": "ok",
        "api": "v1",
        "service": "Visual Merge",
    }
