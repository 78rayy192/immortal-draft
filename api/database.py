from sqlalchemy import create_engine, event
from sqlalchemy.orm import declarative_base, sessionmaker

from api.config import DATABASE_URL

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False}
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


@event.listens_for(engine, "connect")
def configure_sqlite(connection, _):
    connection.create_function("casefold", 1, str.casefold, deterministic=True)


#функция для получения сесиси БД
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
