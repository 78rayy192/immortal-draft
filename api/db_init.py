from sqlalchemy import inspect

from api import crud
from api.config import APP_ENV
from api.database import Base, SessionLocal, engine
from api.models import AuditLog, BotStatus, Guild, GuildSettings, Member, Ticket


def _upgrade_columns() -> None:
    # create_all creates missing tables, but leaves existing week 2 columns alone.
    additions = {
        "guilds": {"bot_present": "BOOLEAN NOT NULL DEFAULT 1"},
        "guild_settings": {
            "tickets_enabled": "BOOLEAN NOT NULL DEFAULT 0",
            "ticket_category_id": "VARCHAR",
        },
        "tickets": {
            "user_name": "VARCHAR NOT NULL DEFAULT ''",
            "channel_id": "VARCHAR",
            "closed_at": "DATETIME",
            "closed_by": "VARCHAR",
        },
    }
    with engine.begin() as connection:
        inspector = inspect(connection)
        for table, definitions in additions.items():
            existing = {column["name"] for column in inspector.get_columns(table)}
            for name, definition in definitions.items():
                if name not in existing:
                    connection.exec_driver_sql(f"ALTER TABLE {table} ADD COLUMN {name} {definition}")
                    if table == "tickets" and name == "user_name":
                        connection.exec_driver_sql("UPDATE tickets SET user_name = user_id")
        for index in AuditLog.__table__.indexes:
            index.create(connection, checkfirst=True)
        connection.exec_driver_sql("DROP INDEX IF EXISTS ix_audit_log_guild_id")


def init_db() -> None:
    Base.metadata.create_all(bind=engine)
    _upgrade_columns()

    with SessionLocal.begin() as db:
        if db.get(BotStatus, 1) is None:
            db.add(BotStatus(id=1, status="offline", guild_count=0))

        if APP_ENV != "dev" or db.query(Guild.id).first() is not None:
            return

        guild_id = crud.DEMO_GUILD_ID
        db.add(Guild(id=guild_id, name="Demo Guild", member_count=42, bot_present=True))
        db.flush()
        db.add(GuildSettings(guild_id=guild_id))
        db.add_all([
            Member(guild_id=guild_id, user_id="demo-user-1", user_name="Алекс"),
            Member(guild_id=guild_id, user_id="demo-user-2", user_name="Саша"),
            Ticket(guild_id=guild_id, user_id="demo-user-2", user_name="Саша", subject="Вопрос по серверу"),
        ])
        crud.add_audit_entry(db, guild_id, "settings.updated", "Созданы настройки по умолчанию", "system", commit=False)
        crud.create_warning(db, guild_id, "demo-user-1", "Алекс", "system", "Пример предупреждения", commit=False)
