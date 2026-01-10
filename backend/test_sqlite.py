import asyncio
import aiosqlite

async def test():
    async with aiosqlite.connect('blog.db') as db:
        await db.execute('CREATE TABLE IF NOT EXISTS posts (id INTEGER PRIMARY KEY, title TEXT, content TEXT)')
        await db.commit()
        print('Database created successfully')

if __name__ == "__main__":
    asyncio.run(test())