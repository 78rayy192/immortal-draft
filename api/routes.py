from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from api import crud
from api.auth import internal_auth
from api.database import get_db
from api.schemas import GuildSettingsUpdate

router = APIRouter(prefix="/api")


@router.get("/health")
async def health():
    return {"ok": True}


@router.get("/guilds/{guild_id}/settings")
def read_guild_settings(guild_id: str, db: Session = Depends(get_db)):
    settings = crud.get_settings(db, guild_id)
    if settings is None:
        raise HTTPException(status_code=404, detail="Guild not found")
    return settings


@router.put("/guilds/{guild_id}/settings")
def update_guild_settings(guild_id: str, payload: GuildSettingsUpdate, db: Session = Depends(get_db)):
    settings = crud.save_settings(db, guild_id, payload.model_dump(exclude_unset=True))
    if settings is None:
        raise HTTPException(status_code=404, detail="Guild not found")
    return settings


@router.get("/guilds/{guild_id}/audit")
def read_guild_audit(
    guild_id: str,
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    action: str | None = None,
    db: Session = Depends(get_db),
):
    if crud.get_guild(db, guild_id) is None:
        raise HTTPException(status_code=404, detail="Guild not found")
    return crud.get_audit(db, guild_id, limit=limit, offset=offset, action=action)


# Add all future bot/internal endpoints to this router. The dependency is
# applied at router level, so no endpoint can accidentally omit the key check.
internal_router = APIRouter(
    prefix="/api/internal",
    dependencies=internal_auth,
)
