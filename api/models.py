from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    Text,
    true,
)
from sqlalchemy.sql import func

from api.database import Base


class Guild(Base):
    __tablename__ = "guilds"

    id = Column(String, primary_key=True)
    name = Column(String)
    member_count = Column(Integer, default=0)
    bot_present = Column(Boolean, nullable=False, server_default=true())


class BotStatus(Base):
    __tablename__ = "bot_status"

    id = Column(Integer, primary_key=True, default=1)
    status = Column(String, default="offline")
    last_heartbeat = Column(String, nullable=True)  # ISO UTC
    guild_count = Column(Integer, default=0)
    latency_ms = Column(Float, nullable=True)


class GuildSettings(Base):
    __tablename__ = "guild_settings"

    guild_id = Column(String, ForeignKey("guilds.id"), primary_key=True)
    moderation_enabled = Column(Boolean, default=False, nullable=False)
    welcome_enabled = Column(Boolean, default=False, nullable=False)
    welcome_channel_id = Column(String, nullable=True)
    welcome_message = Column(
        Text,
        default="Добро пожаловать на сервер, {user}!",
        nullable=False,
    )
    log_channel_id = Column(String, nullable=True)
    tickets_enabled = Column(Boolean, default=False, nullable=False)
    ticket_category_id = Column(String, nullable=True)
    updated_at = Column(DateTime(timezone=True), nullable=True)


class AuditLog(Base):
    __tablename__ = "audit_log"

    id = Column(Integer, primary_key=True, autoincrement=True)
    guild_id = Column(String, ForeignKey("guilds.id"), nullable=False)
    action = Column(String, nullable=False)
    details = Column(Text, nullable=True)
    actor = Column(String, nullable=False)
    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    __table_args__ = (Index("ix_audit_log_guild_id_desc", guild_id, id.desc()),)


class Warning(Base):
    __tablename__ = "warnings"

    id = Column(Integer, primary_key=True, autoincrement=True)
    guild_id = Column(String, ForeignKey("guilds.id"), nullable=False, index=True)
    user_id = Column(String, nullable=False, index=True)
    user_name = Column(String, nullable=False)
    moderator_id = Column(String, nullable=False)
    reason = Column(Text, nullable=False)
    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )


class Member(Base):
    __tablename__ = "members"

    guild_id = Column(String, ForeignKey("guilds.id"), primary_key=True)
    user_id = Column(String, primary_key=True)
    user_name = Column(String, nullable=False)
    joined_at = Column(DateTime(timezone=True), nullable=True)


class Ticket(Base):
    __tablename__ = "tickets"

    id = Column(Integer, primary_key=True, autoincrement=True)
    guild_id = Column(String, ForeignKey("guilds.id"), nullable=False, index=True)
    user_id = Column(String, nullable=False)
    user_name = Column(String, nullable=False)
    subject = Column(String, nullable=False)
    status = Column(String, default="open", nullable=False)  # open / closed
    channel_id = Column(String, nullable=True)
    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
    closed_at = Column(DateTime(timezone=True), nullable=True)
    closed_by = Column(String, nullable=True)


class UserSession(Base):
    __tablename__ = "sessions"

    token = Column(String, primary_key=True)
    user_id = Column(String, nullable=False)
    username = Column(String, nullable=False)
    avatar = Column(String, nullable=True)
    guilds_json = Column(JSON, nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False)
    expires_at = Column(DateTime(timezone=True), nullable=False, index=True)
