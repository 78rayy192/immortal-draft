from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from api import crud, schemas
from api.auth import LOGIN_ERROR, check_access, dashboard_session
from api.database import get_db
from api.models import UserSession

router = APIRouter(prefix="/api")
guild = APIRouter(
    prefix="/guilds/{guild_id}",
    tags=["Дашборд"],
    dependencies=[Depends(check_access)],
    responses={
        **LOGIN_ERROR,
        404: {"model": schemas.ErrorResponse, "description": "Сервер или тикет не найден"},
    },
)
Database = Annotated[Session, Depends(get_db)]
Viewer = Annotated[UserSession | None, Depends(dashboard_session)]
Limit = Annotated[int, Query(ge=1, le=100)]
Offset = Annotated[int, Query(ge=0)]


@router.get("/health", tags=["Состояние"], response_model=schemas.Ok)
async def health():
    return {"ok": True}


@router.get("/status", tags=["Состояние"], response_model=schemas.BotStatusResponse)
def get_status(db: Database):
    return crud.get_bot_status(db)


@router.get(
    "/guilds", tags=["Дашборд"], response_model=list[schemas.GuildResponse], responses=LOGIN_ERROR
)
def get_guilds(db: Database, session: Viewer):
    return crud.list_guilds(db, session.guilds_json if session else None)


@guild.get("/settings", response_model=schemas.GuildSettingsResponse)
def read_guild_settings(guild_id: str, db: Database):
    return crud.get_settings(db, guild_id)


@guild.put("/settings", response_model=schemas.GuildSettingsResponse)
def update_guild_settings(guild_id: str, payload: schemas.GuildSettingsUpdate, db: Database):
    return crud.save_settings(db, guild_id, payload.model_dump(exclude_unset=True))


@guild.get("/audit", response_model=schemas.Page[schemas.AuditEntry])
def read_guild_audit(
    guild_id: str, db: Database, limit: Limit = 20, offset: Offset = 0, action: str | None = None,
):
    return crud.get_audit(db, guild_id, limit=limit, offset=offset, action=action)


@guild.get("/warnings", response_model=schemas.Page[schemas.WarningResponse])
def get_guild_warnings(
    guild_id: str, db: Database, user_id: str | None = None, limit: Limit = 20, offset: Offset = 0,
):
    return crud.list_warnings(db, guild_id, user_id=user_id, limit=limit, offset=offset)


@guild.get("/members", response_model=schemas.Page[schemas.MemberResponse])
def members(
    guild_id: str, db: Database, q: str | None = None, limit: Limit = 20, offset: Offset = 0,
):
    return crud.list_members(db, guild_id, q=q, limit=limit, offset=offset)


@guild.get("/tickets", response_model=schemas.Page[schemas.TicketResponse])
def tickets(
    guild_id: str, db: Database, status: Literal["open", "closed", ""] | None = None,
    limit: Limit = 20, offset: Offset = 0,
):
    return crud.list_tickets(db, guild_id, status=status, limit=limit, offset=offset)


@guild.post("/tickets/{ticket_id}/close", response_model=schemas.TicketResponse)
def close_ticket(guild_id: str, ticket_id: int, db: Database, session: Viewer):
    actor = session.user_id if session else "dashboard"
    result = crud.close_ticket(db, guild_id, ticket_id, actor)
    if result is None:
        raise HTTPException(404, "Ticket not found")
    return result


router.include_router(guild)
