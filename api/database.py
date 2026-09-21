from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

#база в корн каталоге
DATABASE_URL = "sqlite:///./immortal.db"

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False}
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

#функция для получения сесиси БД
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()