from fastapi import APIRouter, Query

from api.auth import internal_auth
from api.db import get_audit, get_settings, save_settings
from api.schemas import GuildSettingsUpdate

router = APIRouter(prefix="/api")


@router.get("/health")
async def health():
    return {"ok": True}


@router.get("/guilds/{guild_id}/settings")
async def read_guild_settings(guild_id: str):
    return get_settings(guild_id)


@router.put("/guilds/{guild_id}/settings")
async def update_guild_settings(guild_id: str, payload: GuildSettingsUpdate):
    return save_settings(guild_id, payload.model_dump())


@router.get("/guilds/{guild_id}/audit")
async def read_guild_audit(
    guild_id: str,
    limit: int = Query(default=20, ge=1, le=100),
):
    return get_audit(guild_id, limit)


# Add all future bot/internal endpoints to this router. The dependency is
# applied at router level, so no endpoint can accidentally omit the key check.
internal_router = APIRouter(
    prefix="/api/internal",
    dependencies=internal_auth,
)
