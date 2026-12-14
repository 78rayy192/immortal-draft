import os
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from api import crud
from api.database import get_db
from api.models import Guild, BotStatus
from api.schemas import (
    BotStatusResponse,
    GuildResponse,
    GuildsSyncRequest,
    HeartbeatRequest,
    WarningCreateRequest,
    WarningCreateResponse,
    WarningResponse,
)

router = APIRouter(prefix="/api")

BOT_OFFLINE_AFTER_SEC = int(os.getenv("BOT_OFFLINE_AFTER_SEC", "60"))


def _parse_heartbeat(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def is_bot_online(last_heartbeat: str | None, status: str | None) -> bool:
    """online только если last_heartbeat не старше BOT_OFFLINE_AFTER_SEC (UTC)."""
    if not status or status.lower() != "online":
        return False
    hb = _parse_heartbeat(last_heartbeat)
    if hb is None:
        return False
    age = (datetime.now(timezone.utc) - hb).total_seconds()
    return age <= BOT_OFFLINE_AFTER_SEC


# список гильдий для фронтенда
@router.get("/guilds", response_model=list[GuildResponse])
def get_guilds(db: Session = Depends(get_db)):
    return db.query(Guild).all()


def update_bot_status(data: HeartbeatRequest, db: Session):
    bot_stat = db.query(BotStatus).filter(BotStatus.id == 1).first()
    if not bot_stat:
        bot_stat = BotStatus(id=1)
        db.add(bot_stat)

    bot_stat.status = data.status
    bot_stat.guild_count = data.guild_count
    bot_stat.latency_ms = data.latency_ms
    bot_stat.last_heartbeat = datetime.now(timezone.utc).isoformat()

    db.commit()
    return {"ok": True}


@router.post("/internal/heartbeat")
def post_internal_heartbeat(data: HeartbeatRequest, db: Session = Depends(get_db)):
    return update_bot_status(data, db)


@router.post("/heartbeat")
def post_heartbeat(data: HeartbeatRequest, db: Session = Depends(get_db)):
    # публичный роут оставит Даниил (удалит при D5); пока совместимость недели 1
    return update_bot_status(data, db)


@router.get("/status", response_model=BotStatusResponse)
def get_status(db: Session = Depends(get_db)):
    bot_stat = db.query(BotStatus).filter(BotStatus.id == 1).first()
    if not bot_stat:
        return BotStatusResponse(online=False, status="offline")

    online = is_bot_online(bot_stat.last_heartbeat, bot_stat.status)
    return BotStatusResponse(
        online=online,
        status="online" if online else "offline",
        last_heartbeat=bot_stat.last_heartbeat,
        guild_count=bot_stat.guild_count,
        latency_ms=bot_stat.latency_ms,
    )


@router.post("/internal/guilds/sync")
def post_guilds_sync(data: GuildsSyncRequest, db: Session = Depends(get_db)):
    payload = [item.model_dump() for item in data.guilds]
    return crud.sync_guilds(db, payload)


@router.post("/internal/warnings", response_model=WarningCreateResponse)
def post_warning(data: WarningCreateRequest, db: Session = Depends(get_db)):
    guild = crud.get_guild(db, data.guild_id)
    if not guild:
        raise HTTPException(status_code=404, detail="Guild not found")

    result = crud.create_warning(
        db,
        guild_id=data.guild_id,
        user_id=data.user_id,
        user_name=data.user_name,
        moderator_id=data.moderator_id,
        reason=data.reason,
    )
    return result


@router.get("/guilds/{guild_id}/warnings", response_model=list[WarningResponse])
def get_guild_warnings(
    guild_id: str,
    user_id: str | None = Query(default=None),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    guild = crud.get_guild(db, guild_id)
    if not guild:
        raise HTTPException(status_code=404, detail="Guild not found")

    return crud.get_warnings(
        db,
        guild_id=guild_id,
        user_id=user_id,
        limit=limit,
        offset=offset,
    )
