from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.db.database import new_session

async def get_session() -> AsyncGenerator[AsyncSession, None]:
    async with new_session() as session:
        yield session