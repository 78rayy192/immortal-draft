from pydantic import BaseModel
from typing import Optional

#для отдачи серверов сайту
class GuildResponse(BaseModel):
    id: str
    name: str
    member_count: Optional[int] = 0

#для приема пинга от бота
class HeartbeatRequest(BaseModel):
    status: str = "online"
    guild_count: int = 0
    latency_ms: Optional[float] = None

#для отдачи статуса на дашборд
class BotStatusResponse(BaseModel):
    online: bool
    status: str
    last_heartbeat: Optional[str] = None
    guild_count: int = 0
    latency_ms: Optional[float] = None