from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy.pool import NullPool

from app.config import settings

# pool_size=10  → hasta 10 conexiones persistentes reutilizables
# max_overflow=20 → hasta 20 conexiones extra en picos de carga
# pool_timeout=30 → espera máx 30 s antes de lanzar error de pool lleno
# pool_recycle=1800 → recicla conexiones cada 30 min para evitar timeouts del servidor
# pool_pre_ping=True → verifica que la conexión sigue viva antes de usarla (evita errores silenciosos)
engine = create_async_engine(
    settings.database_url,
    echo=False,
    future=True,
    pool_size=10,
    max_overflow=20,
    pool_timeout=30,
    pool_recycle=1800,
    pool_pre_ping=True,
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
