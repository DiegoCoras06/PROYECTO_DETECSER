import asyncio
import asyncpg

async def main():
    conn = await asyncpg.connect(
        "postgresql://neondb_owner:npg_tU6K3fzHlkIv@ep-lucky-mouse-atgo2wra-pooler.c-9.us-east-1.aws.neon.tech/neondb?sslmode=require&channel_binding=require"
    )
    print("¡Conexión exitosa!")
    await conn.close()

asyncio.run(main())