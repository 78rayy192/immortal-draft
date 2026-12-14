import re
from datetime import datetime
from typing import Generic, Literal, TypeVar

from pydantic import BaseModel, ConfigDict, Field, field_validator


class Ok(BaseModel):
    ok: bool


class GuildsSynced(Ok):
    upserted: int


class ErrorResponse(BaseModel):
    detail: str


class AuthConfig(BaseModel):
    required: bool
    login_url: str | None


class CurrentUser(BaseModel):
    id: str = Field(min_length=1)
    username: str = Field(min_length=1)
    avatar: str | None = None


class DiscordGuild(BaseModel):
    id: str = Field(min_length=1)
    permissions: int = Field(ge=0)


Item = TypeVar("Item")


class Page(BaseModel, Generic[Item]):
    items: list[Item]
    total: int
    limit: int
    offset: int


class GuildResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    member_count: int | None = 0


class HeartbeatRequest(BaseModel):
    status: str = "online"
    guild_count: int = Field(default=0, ge=0)
    latency_ms: float | None = Field(default=None, ge=0, allow_inf_nan=False)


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
    tickets_enabled: bool = False
    ticket_category_id: str | None = None

    @field_validator("welcome_channel_id", "log_channel_id", "ticket_category_id")
    @classmethod
    def validate_channel_id(cls, value: str | None) -> str | None:
        if value in (None, ""):
            return None
        if not re.fullmatch(r"[0-9]{17,20}", value):
            raise ValueError("Channel ID must contain 17 to 20 digits")
        return value


class GuildSettingsResponse(BaseModel):
    guild_id: str
    moderation_enabled: bool
    welcome_enabled: bool
    welcome_channel_id: str | None
    welcome_message: str
    log_channel_id: str | None
    tickets_enabled: bool
    ticket_category_id: str | None
    updated_at: datetime | None


class AuditEntry(BaseModel):
    id: int
    action: str
    details: str | None
    actor: str
    created_at: datetime


class GuildSyncItem(BaseModel):
    id: str
    name: str
    member_count: int = Field(default=0, ge=0)


class GuildsSyncRequest(BaseModel):
    guilds: list[GuildSyncItem]


class WarningCreateRequest(BaseModel):
    guild_id: str
    user_id: str
    user_name: str
    moderator_id: str
    reason: str = Field(min_length=1, max_length=300)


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
    created_at: datetime


class GuildRequest(BaseModel):
    guild_id: str


class MemberData(BaseModel):
    user_id: str
    user_name: str
    joined_at: datetime | None = None


class MemberJoin(MemberData, GuildRequest):
    pass


class MemberResponse(MemberData):
    warning_count: int


class MemberLeave(GuildRequest):
    user_id: str


class MembersSync(GuildRequest):
    members: list[MemberData]


class Event(GuildRequest):
    action: Literal["kick", "ban", "unban", "cleared"]
    user_id: str
    user_name: str
    moderator_id: str
    details: str


class TicketCreate(GuildRequest):
    user_id: str
    user_name: str
    subject: str = Field(min_length=1, max_length=100)
    channel_id: str = Field(pattern=r"^[0-9]{1,20}$")


class TicketClose(GuildRequest):
    closed_by: str


class TicketResponse(GuildRequest):
    id: int
    user_id: str
    user_name: str
    subject: str
    status: Literal["open", "closed"]
    channel_id: str | None
    created_at: datetime
    closed_at: datetime | None
    closed_by: str | None
