from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from api import crud
from api.database import get_db
from api.schemas import (
    BotStatusResponse,
    GuildResponse,
    GuildsSyncRequest,
    HeartbeatRequest,
    WarningCreateRequest,
    WarningCreateResponse,
)

router = APIRouter(prefix="/api")

# список гильдий для фронтенда
@router.get("/guilds", response_model=list[GuildResponse])
def get_guilds(db: Session = Depends(get_db)):
    return crud.list_guilds(db)


@router.post("/internal/heartbeat")
def post_internal_heartbeat(data: HeartbeatRequest, db: Session = Depends(get_db)):
    return crud.write_heartbeat(db, **data.model_dump())


@router.post("/heartbeat")
def post_heartbeat(data: HeartbeatRequest, db: Session = Depends(get_db)):
    # публичный роут оставит Даниил (удалит при D5); пока совместимость недели 1
    return crud.write_heartbeat(db, **data.model_dump())


@router.get("/status", response_model=BotStatusResponse)
def get_status(db: Session = Depends(get_db)):
    return crud.get_bot_status(db)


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


@router.get("/guilds/{guild_id}/warnings")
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

    return crud.list_warnings(
        db,
        guild_id=guild_id,
        user_id=user_id,
        limit=limit,
        offset=offset,
    )
