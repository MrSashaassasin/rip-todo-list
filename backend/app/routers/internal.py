from typing import Optional, Any
from fastapi import APIRouter, Depends, Header, HTTPException, status
from pydantic import BaseModel
from ..config import CLI_SECRET_KEY
from ..websocket import manager

# include_in_schema=False гарантирует, что внутренний эндпоинт НЕ попадает в Swagger / OpenAPI
router = APIRouter(prefix="/internal", include_in_schema=False)

class BroadcastPayload(BaseModel):
    event: str
    data: Optional[Any] = None

def verify_internal_secret(x_secret: Optional[str] = Header(None, alias="X-Internal-Secret")):
    if not x_secret or x_secret != CLI_SECRET_KEY:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Доступ запрещен"
        )
    return True

@router.post("/broadcast", include_in_schema=False)
async def internal_broadcast(
    payload: BroadcastPayload,
    _: bool = Depends(verify_internal_secret)
):
    """
    Внутренний механизм рассылки WebSocket-уведомлений при модификации БД через CLI.
    Скрыт из документации Swagger (include_in_schema=False).
    """
    await manager.broadcast({
        "event": payload.event,
        "data": payload.data or {}
    })
    return {"status": "broadcast_sent"}
