from typing import Optional

from pydantic import BaseModel, Field


# для отдачи серверов сайту
class GuildResponse(BaseModel):
    id: str
    name: str
    member_count: Optional[int] = 0


# для приема пинга от бота
class HeartbeatRequest(BaseModel):
    status: str = "online"
    guild_count: int = 0
    latency_ms: Optional[float] = None


# для отдачи статуса на дашборд
class BotStatusResponse(BaseModel):
    online: bool
    status: str
    last_heartbeat: Optional[str] = None
    guild_count: int = 0
    latency_ms: Optional[float] = None


class GuildSyncItem(BaseModel):
    id: str
    name: str
    member_count: int = 0


class GuildsSyncRequest(BaseModel):
    guilds: list[GuildSyncItem]


class WarningCreateRequest(BaseModel):
    guild_id: str
    user_id: str
    user_name: str
    moderator_id: str
    reason: str = Field(min_length=1)


class WarningCreateResponse(BaseModel):
    id: int
    total: int


class WarningResponse(BaseModel):
    id: int
    guild_id: str
    user_id: str
    user_name: str
    moderator_id: str
    reason: str
    created_at: Optional[str] = None
