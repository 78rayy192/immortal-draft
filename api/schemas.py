from pydantic import BaseModel, ConfigDict, Field


class GuildResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    member_count: int | None = 0


class HeartbeatRequest(BaseModel):
    status: str = "online"
    guild_count: int = 0
    latency_ms: float | None = None


class BotStatusResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    online: bool
    status: str
    last_heartbeat: str | None = None
    guild_count: int = 0
    latency_ms: float | None = None


class GuildSettingsUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    moderation_enabled: bool
    welcome_enabled: bool
    welcome_channel_id: str | None = None
    welcome_message: str = Field(min_length=1, max_length=500)
    log_channel_id: str | None = None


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
    created_at: str | None = None
