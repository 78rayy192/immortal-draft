from api.database import Base, engine, SessionLocal
from api.models import Guild, BotStatus

def init_db():
    #создаем таблицы в базе если их нет
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()
    
    #проверяем статус бота, создаем базовый офлайн
    bot_stat = db.query(BotStatus).filter(BotStatus.id == 1).first()
    if not bot_stat:
        db.add(BotStatus(id=1, status="offline", guild_count=0))

    #добавляем демо-гильдию чтобы фронт сразу увидел сервер в селекторе
    demo_guild = db.query(Guild).filter(Guild.id == "demo-guild-1").first()
    if not demo_guild:
        db.add(Guild(id="demo-guild-1", name="Demo Guild", member_count=42))

    db.commit()
    db.close()