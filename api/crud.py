import json
import secrets
from datetime import datetime, timedelta, timezone

from sqlalchemy import func, update
from sqlalchemy.dialects.sqlite import insert
from sqlalchemy.orm import Session

from api.config import BOT_OFFLINE_AFTER_SEC
from api.models import (
    AuditLog,
    BotStatus,
    Guild,
    GuildSettings,
    Member,
    Ticket,
    UserSession,
    Warning,
)

DEMO_GUILD_ID = "demo-guild-1"
DEFAULT_WELCOME_MESSAGE = GuildSettings.welcome_message.default.arg
SETTINGS_DEFAULTS = {
    "moderation_enabled": False,
    "welcome_enabled": False,
    "welcome_channel_id": None,
    "welcome_message": DEFAULT_WELCOME_MESSAGE,
    "log_channel_id": None,
    "tickets_enabled": False,
    "ticket_category_id": None,
}
CHANNEL_FIELDS = {"welcome_channel_id", "log_channel_id", "ticket_category_id"}


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def as_utc(value: datetime) -> datetime:
    return value.astimezone(timezone.utc) if value.tzinfo else value.replace(tzinfo=timezone.utc)


def utc_iso(value: datetime | None) -> str | None:
    return as_utc(value).isoformat().replace("+00:00", "Z") if value is not None else None


def get_guild(db: Session, guild_id: str) -> Guild | None:
    return db.get(Guild, guild_id)


def default_settings_dict(guild_id: str) -> dict:
    return {"guild_id": guild_id, **SETTINGS_DEFAULTS, "updated_at": None}


def settings_to_dict(row: GuildSettings) -> dict:
    return {
        "guild_id": row.guild_id,
        **{key: getattr(row, key) for key in SETTINGS_DEFAULTS},
        "updated_at": utc_iso(row.updated_at),
    }


def get_settings(db: Session, guild_id: str) -> dict | None:
    if get_guild(db, guild_id) is None:
        return None
    row = db.get(GuildSettings, guild_id)
    if row is None:
        db.execute(insert(GuildSettings).values(guild_id=guild_id).on_conflict_do_nothing())
        db.commit()
        row = db.get(GuildSettings, guild_id)
    return settings_to_dict(row)


def get_settings_changes(before: dict, after: dict) -> list[tuple[str, object, object]]:
    return [(key, before[key], after[key]) for key in SETTINGS_DEFAULTS if before[key] != after[key]]


def save_settings(db: Session, guild_id: str, data: dict, actor: str = "dashboard") -> dict | None:
    if get_guild(db, guild_id) is None:
        return None
    row = db.get(GuildSettings, guild_id)
    before = settings_to_dict(row) if row is not None else default_settings_dict(guild_id)
    after = {key: data.get(key, before[key]) for key in SETTINGS_DEFAULTS}
    for key in CHANNEL_FIELDS:
        if after[key] == "":
            after[key] = None
    if row is None:
        row = GuildSettings(guild_id=guild_id)
        db.add(row)
    for key, value in after.items():
        setattr(row, key, value)
    row.updated_at = utcnow()
    for key, old, new in get_settings_changes(before, after):
        details = f"{key}: {json.dumps(old, ensure_ascii=False)} → {json.dumps(new, ensure_ascii=False)}"
        add_audit_entry(db, guild_id, "settings.updated", details, actor, commit=False)
    db.commit()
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


def _page(query, order, serialize, limit: int, offset: int) -> dict:
    total = query.count()
    rows = query.order_by(*order).offset(offset).limit(limit).all()
    return {"items": [serialize(row) for row in rows], "total": total, "limit": limit, "offset": offset}


def _audit_to_dict(row: AuditLog) -> dict:
    return {
        "id": row.id,
        "action": row.action,
        "details": row.details,
        "actor": row.actor,
        "created_at": utc_iso(row.created_at),
    }


def get_audit(
    db: Session, guild_id: str, limit: int = 20, offset: int = 0, action: str | None = None
) -> dict:
    query = db.query(AuditLog).filter(AuditLog.guild_id == guild_id)
    if action is not None:
        query = query.filter(AuditLog.action == action)
    return _page(query, (AuditLog.id.desc(),), _audit_to_dict, limit, offset)


def create_warning(
    db: Session,
    guild_id: str,
    user_id: str,
    user_name: str,
    moderator_id: str,
    reason: str,
    *,
    commit: bool = True,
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

    result = {"id": warning.id, "total": count_warnings(db, guild_id, user_id)}
    if commit:
        db.commit()
    return result


def _warning_query(db: Session, guild_id: str, user_id: str | None):
    query = db.query(Warning).filter(Warning.guild_id == guild_id)
    if user_id:
        query = query.filter(Warning.user_id == user_id)
    return query


def _warning_to_dict(row: Warning) -> dict:
    return {
        "id": row.id,
        "guild_id": row.guild_id,
        "user_id": row.user_id,
        "user_name": row.user_name,
        "moderator_id": row.moderator_id,
        "reason": row.reason,
        "created_at": utc_iso(row.created_at),
    }


def count_warnings(db: Session, guild_id: str, user_id: str) -> int:
    return db.query(Warning).filter_by(guild_id=guild_id, user_id=user_id).count()


def get_warnings(db: Session, guild_id: str, user_id: str, limit: int = 10) -> list[dict]:
    rows = (
        db.query(Warning).filter_by(guild_id=guild_id, user_id=user_id)
        .order_by(Warning.id.desc()).limit(min(limit, 10)).all()
    )
    return [_warning_to_dict(row) for row in rows]


def list_warnings(
    db: Session, guild_id: str, user_id: str | None = None, limit: int = 20, offset: int = 0
) -> dict:
    query = _warning_query(db, guild_id, user_id)
    return _page(query, (Warning.id.desc(),), _warning_to_dict, limit, offset)


def sync_guilds(db: Session, guilds: list[dict]) -> dict:
    seen = set()
    for item in guilds:
        guild_id = str(item["id"])
        if guild_id == DEMO_GUILD_ID:
            continue
        values = {
            "name": item.get("name") or guild_id,
            "member_count": int(item.get("member_count") or 0),
            "bot_present": True,
        }
        db.execute(
            insert(Guild).values(id=guild_id, **values)
            .on_conflict_do_update(index_elements=[Guild.id], set_=values)
        )
        seen.add(guild_id)
    db.execute(
        update(Guild)
        .where(Guild.id != DEMO_GUILD_ID, Guild.bot_present.is_(True), Guild.id.not_in(seen))
        .values(bot_present=False)
    )
    db.commit()
    return {"ok": True, "upserted": len(seen)}


def list_guilds(db: Session, guild_ids: list[str] | None = None) -> list[Guild]:
    query = db.query(Guild).filter(Guild.bot_present.is_(True))
    if guild_ids is not None:
        query = query.filter(Guild.id.in_(guild_ids), Guild.id != DEMO_GUILD_ID)
    return query.order_by(Guild.name, Guild.id).all()


def write_heartbeat(
    db: Session, status: str = "online", guild_count: int = 0, latency_ms: float | None = None
) -> dict:
    values = {
        "status": status,
        "guild_count": guild_count,
        "latency_ms": latency_ms,
        "last_heartbeat": utc_iso(utcnow()),
    }
    db.execute(
        insert(BotStatus).values(id=1, **values)
        .on_conflict_do_update(index_elements=[BotStatus.id], set_=values)
    )
    db.commit()
    return {"ok": True}


def get_bot_status(db: Session) -> dict:
    row = db.get(BotStatus, 1)
    heartbeat = None
    if row is not None and row.last_heartbeat:
        try:
            heartbeat = as_utc(datetime.fromisoformat(row.last_heartbeat))
        except ValueError:
            pass
    online = heartbeat is not None and (utcnow() - heartbeat).total_seconds() <= BOT_OFFLINE_AFTER_SEC
    return {
        "online": online,
        "status": "online" if online else "offline",
        "last_heartbeat": utc_iso(heartbeat),
        "guild_count": row.guild_count if row is not None else 0,
        "latency_ms": row.latency_ms if row is not None else None,
    }


def _member_values(item: dict) -> dict:
    joined_at = item.get("joined_at")
    if isinstance(joined_at, str):
        joined_at = datetime.fromisoformat(joined_at)
    return {
        "user_id": item["user_id"],
        "user_name": item["user_name"],
        "joined_at": as_utc(joined_at) if joined_at is not None else None,
    }


def sync_members(db: Session, guild_id: str, members: list[dict]) -> dict:
    replacement = {item["user_id"]: _member_values(item) for item in members}
    db.query(Member).filter_by(guild_id=guild_id).delete()
    if replacement:
        db.execute(insert(Member), [{"guild_id": guild_id, **item} for item in replacement.values()])
    db.commit()
    return {"ok": True}


def join_member(
    db: Session, guild_id: str, user_id: str, user_name: str, joined_at: datetime | str | None = None
) -> dict:
    values = _member_values({"user_id": user_id, "user_name": user_name, "joined_at": joined_at})
    db.execute(
        insert(Member).values(guild_id=guild_id, **values).on_conflict_do_update(
            index_elements=[Member.guild_id, Member.user_id],
            set_={"user_name": values["user_name"], "joined_at": values["joined_at"]},
        )
    )
    db.commit()
    return {"ok": True}


def leave_member(db: Session, guild_id: str, user_id: str) -> dict:
    db.query(Member).filter_by(guild_id=guild_id, user_id=user_id).delete()
    db.commit()
    return {"ok": True}


def list_members(
    db: Session, guild_id: str, q: str | None = None, limit: int = 20, offset: int = 0
) -> dict:
    members = db.query(Member).filter_by(guild_id=guild_id)
    if q:
        members = members.filter(func.instr(func.casefold(Member.user_name), q.casefold()) > 0)
    counts = (
        db.query(Warning.user_id, func.count().label("warning_count"))
        .filter_by(guild_id=guild_id).group_by(Warning.user_id).subquery()
    )
    total = members.count()
    rows = (
        members.outerjoin(counts, Member.user_id == counts.c.user_id)
        .add_columns(func.coalesce(counts.c.warning_count, 0))
        .order_by(func.casefold(Member.user_name), Member.user_id).offset(offset).limit(limit).all()
    )
    items = [
        {
            "user_id": row.user_id,
            "user_name": row.user_name,
            "joined_at": utc_iso(row.joined_at),
            "warning_count": count,
        }
        for row, count in rows
    ]
    return {"items": items, "total": total, "limit": limit, "offset": offset}


def _ticket_to_dict(row: Ticket) -> dict:
    return {
        "id": row.id,
        "guild_id": row.guild_id,
        "user_id": row.user_id,
        "user_name": row.user_name,
        "subject": row.subject,
        "status": row.status,
        "channel_id": row.channel_id,
        "created_at": utc_iso(row.created_at),
        "closed_at": utc_iso(row.closed_at),
        "closed_by": row.closed_by,
    }


def create_ticket(
    db: Session, guild_id: str, user_id: str, user_name: str, subject: str, channel_id: str | None
) -> dict:
    row = Ticket(guild_id=guild_id, user_id=user_id, user_name=user_name, subject=subject, channel_id=channel_id)
    db.add(row)
    db.flush()
    add_audit_entry(db, guild_id, "ticket.opened", f"ticket_id={row.id}, subject={subject}", user_id, commit=False)
    db.commit()
    return _ticket_to_dict(row)


def list_tickets(
    db: Session, guild_id: str, status: str | None = None, limit: int = 20, offset: int = 0
) -> dict:
    query = db.query(Ticket).filter_by(guild_id=guild_id)
    if status:
        query = query.filter_by(status=status)
    return _page(query, (Ticket.id.desc(),), _ticket_to_dict, limit, offset)


def close_ticket(db: Session, guild_id: str, ticket_id: int, closed_by: str) -> dict | None:
    result = db.execute(
        update(Ticket).where(Ticket.id == ticket_id, Ticket.guild_id == guild_id, Ticket.status == "open")
        .values(status="closed", closed_at=utcnow(), closed_by=closed_by)
    )
    if result.rowcount:
        add_audit_entry(db, guild_id, "ticket.closed", f"ticket_id={ticket_id}", closed_by, commit=False)
    db.commit()
    row = db.query(Ticket).filter_by(id=ticket_id, guild_id=guild_id).one_or_none()
    return _ticket_to_dict(row) if row is not None else None


def pending_tickets(db: Session) -> list[dict]:
    rows = (
        db.query(Ticket)
        .filter(Ticket.status == "closed", Ticket.channel_id.is_not(None), Ticket.channel_id != "")
        .order_by(Ticket.closed_at, Ticket.id).limit(50).all()
    )
    return [_ticket_to_dict(row) for row in rows]


def ack_ticket(db: Session, guild_id: str, ticket_id: int) -> dict | None:
    row = db.query(Ticket).filter_by(id=ticket_id, guild_id=guild_id, status="closed").one_or_none()
    if row is None:
        return None
    row.channel_id = None
    db.commit()
    return {"ok": True}


def create_session(
    db: Session, user_id: str, username: str, avatar: str | None, guild_ids: list[str]
) -> UserSession:
    now = utcnow()
    row = UserSession(
        token=secrets.token_urlsafe(32), user_id=user_id, username=username, avatar=avatar,
        guilds_json=guild_ids, created_at=now, expires_at=now + timedelta(days=7),
    )
    db.add(row)
    db.commit()
    return row


def get_session(db: Session, token: str) -> UserSession | None:
    return db.query(UserSession).filter(UserSession.token == token, UserSession.expires_at > utcnow()).one_or_none()


def delete_session(db: Session, token: str) -> None:
    db.query(UserSession).filter_by(token=token).delete()
    db.commit()


def delete_expired_sessions(db: Session) -> int:
    removed = db.query(UserSession).filter(UserSession.expires_at <= utcnow()).delete()
    db.commit()
    return removed
