import asyncio
import logging
from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage
from config import BOT_TOKEN
from handlers import start, train, history
from database.db import Database

logging.basicConfig(level=logging.INFO)

db = Database()


async def main():
    bot = Bot(token=BOT_TOKEN)
    dp = Dispatcher(storage=MemoryStorage())

    # Инициализация БД
    await db.create_pool()  # <-- ЭТО КРИТИЧЕСКИ ВАЖНО
    bot.db = db

    dp.include_router(start.router)
    dp.include_router(train.router)
    dp.include_router(history.router)

    try:
        await dp.start_polling(bot)
    finally:
        await db.close()


if __name__ == '__main__':
    asyncio.run(main())