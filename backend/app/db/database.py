
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from backend.app.core.config import settings

engine = create_async_engine(
    settings.DATABASE_URL_asyncpg,
    echo=settings.DEBUG,
    pool_pre_ping=True,
)

new_session = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
)