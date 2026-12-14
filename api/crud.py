from datetime import datetime, timezone
from typing import Optional

from sqlalchemy.orm import Session

from api.models import AuditLog, Guild, GuildSettings, Warning

DEFAULT_WELCOME_MESSAGE = "Добро пожаловать на сервер, {user}!"


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def get_guild(db: Session, guild_id: str) -> Optional[Guild]:
    return db.query(Guild).filter(Guild.id == guild_id).first()


def default_settings_dict(guild_id: str) -> dict:
    return {
        "guild_id": guild_id,
        "moderation_enabled": False,
        "welcome_enabled": False,
        "welcome_channel_id": None,
        "welcome_message": DEFAULT_WELCOME_MESSAGE,
        "log_channel_id": None,
        "updated_at": None,
    }


def settings_to_dict(row: GuildSettings) -> dict:
    updated = row.updated_at
    if updated is not None and getattr(updated, "tzinfo", None) is None:
        updated = updated.replace(tzinfo=timezone.utc)
    return {
        "guild_id": row.guild_id,
        "moderation_enabled": row.moderation_enabled,
        "welcome_enabled": row.welcome_enabled,
        "welcome_channel_id": row.welcome_channel_id,
        "welcome_message": row.welcome_message,
        "log_channel_id": row.log_channel_id,
        "updated_at": updated.isoformat() if updated else None,
    }


def get_settings(db: Session, guild_id: str) -> dict:
    """Вернуть настройки гильдии или значения по умолчанию."""
    row = db.query(GuildSettings).filter(GuildSettings.guild_id == guild_id).first()
    if not row:
        return default_settings_dict(guild_id)
    return settings_to_dict(row)


def save_settings(db: Session, guild_id: str, data: dict) -> dict:
    """Создать или обновить настройки гильдии."""
    row = db.query(GuildSettings).filter(GuildSettings.guild_id == guild_id).first()
    if not row:
        row = GuildSettings(guild_id=guild_id)
        db.add(row)

    row.moderation_enabled = bool(data.get("moderation_enabled", False))
    row.welcome_enabled = bool(data.get("welcome_enabled", False))
    row.welcome_channel_id = data.get("welcome_channel_id")
    row.welcome_message = data.get("welcome_message") or DEFAULT_WELCOME_MESSAGE
    row.log_channel_id = data.get("log_channel_id")
    row.updated_at = utcnow()

    db.commit()
    db.refresh(row)
    return settings_to_dict(row)


def add_audit_entry(
    db: Session,
    guild_id: str,
    action: str,
    details: str,
    actor: str,
    *,
    commit: bool = True,
) -> AuditLog:
    entry = AuditLog(
        guild_id=guild_id,
        action=action,
        details=details,
        actor=actor,
        created_at=utcnow(),
    )
    db.add(entry)
    if commit:
        db.commit()
        db.refresh(entry)
    return entry


def get_audit(db: Session, guild_id: str, limit: int = 20) -> list[dict]:
    rows = (
        db.query(AuditLog)
        .filter(AuditLog.guild_id == guild_id)
        .order_by(AuditLog.id.desc())
        .limit(limit)
        .all()
    )
    result = []
    for row in rows:
        created = row.created_at
        if created is not None and getattr(created, "tzinfo", None) is None:
            created = created.replace(tzinfo=timezone.utc)
        result.append(
            {
                "id": row.id,
                "action": row.action,
                "details": row.details,
                "actor": row.actor,
                "created_at": created.isoformat() if created else None,
            }
        )
    return result


def create_warning(
    db: Session,
    guild_id: str,
    user_id: str,
    user_name: str,
    moderator_id: str,
    reason: str,
) -> dict:
    warning = Warning(
        guild_id=guild_id,
        user_id=user_id,
        user_name=user_name,
        moderator_id=moderator_id,
        reason=reason,
        created_at=utcnow(),
    )
    db.add(warning)
    db.flush()

    add_audit_entry(
        db,
        guild_id=guild_id,
        action="warning.created",
        details=f"user_id={user_id}, reason={reason}",
        actor=moderator_id,
        commit=False,
    )

    db.commit()
    db.refresh(warning)

    total = (
        db.query(Warning)
        .filter(Warning.guild_id == guild_id, Warning.user_id == user_id)
        .count()
    )
    return {"id": warning.id, "total": total}


def get_warnings(
    db: Session,
    guild_id: str,
    user_id: Optional[str] = None,
    limit: int = 10,
    offset: int = 0,
) -> list[dict]:
    query = db.query(Warning).filter(Warning.guild_id == guild_id)
    if user_id:
        query = query.filter(Warning.user_id == user_id)

    rows = query.order_by(Warning.id.desc()).offset(offset).limit(limit).all()
    result = []
    for row in rows:
        created = row.created_at
        if created is not None and getattr(created, "tzinfo", None) is None:
            created = created.replace(tzinfo=timezone.utc)
        result.append(
            {
                "id": row.id,
                "guild_id": row.guild_id,
                "user_id": row.user_id,
                "user_name": row.user_name,
                "moderator_id": row.moderator_id,
                "reason": row.reason,
                "created_at": created.isoformat() if created else None,
            }
        )
    return result


def sync_guilds(db: Session, guilds: list[dict]) -> dict:
    """Добавить или обновить гильдии, где есть бот."""
    upserted = 0
    for item in guilds:
        guild_id = str(item["id"])
        name = item.get("name") or guild_id
        member_count = int(item.get("member_count") or 0)

        row = db.query(Guild).filter(Guild.id == guild_id).first()
        if row:
            row.name = name
            row.member_count = member_count
        else:
            db.add(Guild(id=guild_id, name=name, member_count=member_count))
        upserted += 1

    db.commit()
    return {"ok": True, "upserted": upserted}
