from datetime import datetime
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from api.database import get_db
from api.models import Guild, BotStatus
from api.schemas import GuildResponse, HeartbeatRequest, BotStatusResponse

router = APIRouter(prefix="/api")

#список гильдий для фронтенда
@router.get("/guilds", response_model=list[GuildResponse])
def get_guilds(db: Session = Depends(get_db)):
    return db.query(Guild).all()

#вспомогательная функция сохранения хёртбит
def update_bot_status(data: HeartbeatRequest, db: Session):
    bot_stat = db.query(BotStatus).filter(BotStatus.id == 1).first()
    if not bot_stat:
        bot_stat = BotStatus(id=1)
        db.add(bot_stat)

    bot_stat.status = data.status
    bot_stat.guild_count = data.guild_count
    bot_stat.latency_ms = data.latency_ms
    bot_stat.last_heartbeat = datetime.now().isoformat()

    db.commit()
    return {"ok": True}


@router.post("/internal/heartbeat")
def post_internal_heartbeat(data: HeartbeatRequest, db: Session = Depends(get_db)):
    return update_bot_status(data, db)


@router.post("/heartbeat")
def post_heartbeat(data: HeartbeatRequest, db: Session = Depends(get_db)):
    return update_bot_status(data, db)

#статус бота для дашборда
@router.get("/status", response_model=BotStatusResponse)
def get_status(db: Session = Depends(get_db)):
    bot_stat = db.query(BotStatus).filter(BotStatus.id == 1).first()
    if not bot_stat:
        return BotStatusResponse(online=False, status="offline")

    is_online = bot_stat.status.lower() == "online"

    return BotStatusResponse(
        online=is_online,
        status=bot_stat.status,
        last_heartbeat=bot_stat.last_heartbeat,
        guild_count=bot_stat.guild_count,
        latency_ms=bot_stat.latency_ms,
    )