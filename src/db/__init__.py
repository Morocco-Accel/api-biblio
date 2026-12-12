from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from src.core.config import settings

# Hosted MySQL (e.g. Aiven) requires TLS; PyMySQL takes it as connect_args, not a URL flag.
DB_CONNECT_ARGS = {"ssl": {}} if settings.MYSQL_SSL else {}

engine = create_engine(settings.DATABASE_URL, pool_pre_ping=True, connect_args=DB_CONNECT_ARGS)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
