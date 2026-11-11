from api.crud import DEFAULT_WELCOME_MESSAGE, add_audit_entry
from api.database import Base, SessionLocal, engine
from api.models import (
    AuditLog,
    BotStatus,
    Guild,
    GuildSettings,
    Member,
    Ticket,
    Warning,
)


def init_db():
    # создаем таблицы в базе если их нет
    # импорт моделей выше нужен, чтобы Base.metadata их увидел
    _ = (Member, Ticket, Warning)
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()

    # проверяем статус бота, создаем базовый офлайн
    bot_stat = db.query(BotStatus).filter(BotStatus.id == 1).first()
    if not bot_stat:
        db.add(BotStatus(id=1, status="offline", guild_count=0))

    # демо-гильдия чтобы фронт сразу увидел сервер в селекторе
    demo_guild = db.query(Guild).filter(Guild.id == "demo-guild-1").first()
    if not demo_guild:
        db.add(Guild(id="demo-guild-1", name="Demo Guild", member_count=42))

    db.flush()

    # seed: настройки по умолчанию у Demo Guild
    demo_settings = (
        db.query(GuildSettings).filter(GuildSettings.guild_id == "demo-guild-1").first()
    )
    if not demo_settings:
        db.add(
            GuildSettings(
                guild_id="demo-guild-1",
                moderation_enabled=False,
                welcome_enabled=False,
                welcome_channel_id=None,
                welcome_message=DEFAULT_WELCOME_MESSAGE,
                log_channel_id=None,
                updated_at=None,
            )
        )

    # seed: пара записей журнала
    audit_count = (
        db.query(AuditLog).filter(AuditLog.guild_id == "demo-guild-1").count()
    )
    if audit_count == 0:
        add_audit_entry(
            db,
            guild_id="demo-guild-1",
            action="settings.updated",
            details="seed: созданы настройки по умолчанию",
            actor="system",
            commit=False,
        )
        add_audit_entry(
            db,
            guild_id="demo-guild-1",
            action="settings.updated",
            details="welcome_enabled: false → false",
            actor="dashboard",
            commit=False,
        )

    db.commit()
    db.close()
