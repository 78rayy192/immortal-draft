from sqlalchemy import Column, Integer, String, Float
from api.database import Base

class Guild(Base):
    __tablename__ = "guilds"

    id = Column(String, primary_key=True)
    name = Column(String)
    member_count = Column(Integer, default=0)


class BotStatus(Base):
    __tablename__ = "bot_status"

    id = Column(Integer, primary_key=True, default=1)
    status = Column(String, default="offline")
    last_heartbeat = Column(String, nullable=True) #храним просто строкой даты
    guild_count = Column(Integer, default=0)
    latency_ms = Column(Float, nullable=True)