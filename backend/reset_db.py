import asyncio
from app.database import engine, Base
from app import models  # importante: asegura que todos los modelos se registren

async def reset():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    print("Tablas reiniciadas correctamente.")

asyncio.run(reset())