import asyncio
import logging
from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage
from config import BOT_TOKEN
from database.db import Database
from handlers import start, train, history, profile, admin, admin_exercises, help
from utils.reminder import setup_scheduler

logging.basicConfig(level=logging.INFO)

db = Database()

async def main():
    bot = Bot(token=BOT_TOKEN)
    dp = Dispatcher(storage=MemoryStorage())

    # Инициализация БД
    await db.create_pool()
    bot.db = db

    # Регистрация роутеров
    dp.include_router(start.router)
    dp.include_router(train.router)
    dp.include_router(history.router)
    dp.include_router(help.router)
    dp.include_router(profile.router)
    dp.include_router(admin.router)
    dp.include_router(admin_exercises.router)  # если есть отдельный файл

    # Запуск планировщика напоминаний
    setup_scheduler(bot, db)

    try:
        await dp.start_polling(bot)
    finally:
        await db.close()

if __name__ == '__main__':
    asyncio.run(main())