from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from api import crud, schemas
from api.auth import internal_auth, require_guild
from api.database import get_db

router = APIRouter(
    prefix="/api/internal",
    tags=["Бот"],
    dependencies=internal_auth,
    responses={
        401: {"model": schemas.ErrorResponse, "description": "Неверный или отсутствующий X-Internal-Key"},
    },
)
Database = Annotated[Session, Depends(get_db)]
EVENT_ACTIONS = {
    "kick": "member.kicked", "ban": "member.banned",
    "unban": "member.unbanned", "cleared": "messages.cleared",
}


@router.post("/heartbeat", response_model=schemas.Ok)
def heartbeat(data: schemas.HeartbeatRequest, db: Database):
    return crud.write_heartbeat(db, **data.model_dump())


@router.post("/guilds/sync", response_model=schemas.GuildsSynced)
def sync_guilds(data: schemas.GuildsSyncRequest, db: Database):
    return crud.sync_guilds(db, [item.model_dump() for item in data.guilds])


@router.get("/guilds/{guild_id}/settings", response_model=schemas.GuildSettingsResponse)
def settings(guild_id: str, db: Database):
    require_guild(db, guild_id)
    return crud.get_settings(db, guild_id)


@router.get("/guilds/{guild_id}/warnings", response_model=list[schemas.WarningResponse])
def warnings(guild_id: str, user_id: str, db: Database):
    require_guild(db, guild_id)
    return crud.get_warnings(db, guild_id, user_id)


@router.post("/warnings", response_model=schemas.WarningCreateResponse)
def create_warning(data: schemas.WarningCreateRequest, db: Database):
    require_guild(db, data.guild_id)
    return crud.create_warning(db, **data.model_dump())


@router.post("/events", response_model=schemas.Ok)
def event(data: schemas.Event, db: Database):
    require_guild(db, data.guild_id)
    details = data.details if data.action == "cleared" else (
        f"{data.user_name} ({data.user_id}) — {data.details}"
    )
    crud.add_audit_entry(db, data.guild_id, EVENT_ACTIONS[data.action], details, data.moderator_id)
    return {"ok": True}


@router.post("/members/sync", response_model=schemas.Ok)
def sync_members(data: schemas.MembersSync, db: Database):
    require_guild(db, data.guild_id)
    return crud.sync_members(db, **data.model_dump())


@router.post("/members/join", response_model=schemas.Ok)
def join(data: schemas.MemberJoin, db: Database):
    require_guild(db, data.guild_id)
    return crud.join_member(db, **data.model_dump())


@router.post("/members/leave", response_model=schemas.Ok)
def leave(data: schemas.MemberLeave, db: Database):
    require_guild(db, data.guild_id)
    return crud.leave_member(db, **data.model_dump())


@router.post("/tickets", response_model=schemas.TicketResponse)
def create_ticket(data: schemas.TicketCreate, db: Database):
    require_guild(db, data.guild_id)
    return crud.create_ticket(db, **data.model_dump())


@router.post("/tickets/{ticket_id}/close", response_model=schemas.TicketResponse)
def close_ticket(ticket_id: int, data: schemas.TicketClose, db: Database):
    require_guild(db, data.guild_id)
    result = crud.close_ticket(db, data.guild_id, ticket_id, data.closed_by)
    if result is None:
        raise HTTPException(404, "Ticket not found")
    return result


@router.get("/tickets/pending", response_model=list[schemas.TicketResponse])
def pending(db: Database):
    return crud.pending_tickets(db)


@router.post("/tickets/{ticket_id}/acked", response_model=schemas.Ok)
def acknowledge(ticket_id: int, data: schemas.GuildRequest, db: Database):
    result = crud.ack_ticket(db, data.guild_id, ticket_id)
    if result is None:
        raise HTTPException(404, "Ticket not found")
    return result
