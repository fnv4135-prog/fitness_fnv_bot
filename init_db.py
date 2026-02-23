import asyncio
import asyncpg
from config import DATABASE_URL


async def init():
    conn = await asyncpg.connect(DATABASE_URL)
    await conn.execute('''
        CREATE TABLE IF NOT EXISTS users (
            user_id BIGINT PRIMARY KEY,
            username TEXT,
            first_name TEXT,
            registered_at TIMESTAMP DEFAULT NOW(),
            last_activity TIMESTAMP DEFAULT NOW(),
            preferences JSONB
        );

        CREATE TABLE IF NOT EXISTS workouts (
            id SERIAL PRIMARY KEY,
            user_id BIGINT REFERENCES users(user_id) ON DELETE CASCADE,
            goal TEXT,
            level TEXT,
            inventory TEXT,
            duration INT,
            additional TEXT,
            prompt TEXT,
            response TEXT,
            created_at TIMESTAMP DEFAULT NOW(),
            rating SMALLINT
        );
    ''')
    await conn.close()
    print("Tables created")


if __name__ == "__main__":
    asyncio.run(init())