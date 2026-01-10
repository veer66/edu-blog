import aiosqlite
import asyncio

async def init():
    async with aiosqlite.connect('blog.db') as db:
        await db.execute('CREATE TABLE IF NOT EXISTS test (id INTEGER)')
        await db.commit()

if __name__ == "__main__":
    asyncio.run(init())