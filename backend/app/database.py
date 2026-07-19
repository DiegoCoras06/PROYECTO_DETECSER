from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy.pool import NullPool

from app.config import settings

# Para Neon (PostgreSQL serverless) se usa NullPool para evitar conexiones persistentes
# que el servidor corta silenciosamente. SSL se pasa via connect_args porque asyncpg
# no soporta ?ssl=require como query string en la URL.
_db_url = settings.database_url.replace("?ssl=require", "").replace("&ssl=require", "")

engine = create_async_engine(
    _db_url,
    echo=False,
    future=True,
    poolclass=NullPool,
    connect_args={"ssl": "require"},
)

AsyncSessionLocal = async_sessionmaker(
    engine,
    expire_on_commit=False,
    class_=AsyncSession,
)


class Base(DeclarativeBase):
    pass


async def get_db():
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()
