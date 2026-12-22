"""notifications API routes."""

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from backend.db.models import User
from backend.services.notifications import clear_user_notifications, get_unread_count, get_user_notifications, mark_read
from backend.api.common import get_current_user

router = APIRouter(prefix="/api", tags=["api"])


class MarkReadRequest(BaseModel):
    notification_id: int


@router.get("/notifications")
async def get_notifications(user: User = Depends(get_current_user)):
    items = await get_user_notifications(user.id, limit=30)
    unread = await get_unread_count(user.id)

    return {
        "items": [
            {
                "id": n.id,
                "type": n.type,
                "title": n.title,
                "text": n.text,
                "icon": n.icon,
                "color": n.color,
                "payload": n.payload,
                "is_read": n.is_read,
                "created_at": n.created_at.isoformat(),
            }
            for n in items
        ],
        "unread": unread,
    }


@router.post("/notifications/read")
async def read_notification(
    payload: MarkReadRequest,
    user: User = Depends(get_current_user),
):
    ok = await mark_read(user.id, payload.notification_id)
    if not ok:
        raise HTTPException(404, "Уведомление не найдено")

    unread = await get_unread_count(user.id)
    return {"ok": True, "unread": unread}


@router.delete("/notifications/clear")
async def clear_notifications(user: User = Depends(get_current_user)):
    deleted = await clear_user_notifications(user.id)
    return {"ok": True, "deleted": deleted, "unread": 0}
