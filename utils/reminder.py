import logging
from datetime import datetime, timedelta
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from aiogram import Bot
from database.db import Database

logger = logging.getLogger(__name__)

async def check_workouts_and_remind(bot: Bot, db: Database):
    """Проверяет пользователей и отправляет напоминания о тренировках."""
    async with db.pool.acquire() as conn:
        rows = await conn.fetch('''
            SELECT user_id, first_name, preferences->>'trainings_per_week' as tpw, last_reminded
            FROM users
            WHERE preferences ? 'trainings_per_week'
        ''')

    now = datetime.now()
    start_of_week = now - timedelta(days=now.weekday())

    for row in rows:
        tpw = row['tpw']
        if not tpw:
            continue
        tpw = int(tpw)
        user_id = row['user_id']
        first_name = row['first_name'] or 'Пользователь'
        last_reminded = row['last_reminded']

        # Подсчитываем тренировки за неделю
        workouts_done = await db.get_weekly_workouts_count(user_id)

        # Если план не выполнен и прошло больше 2 дней с последнего напоминания (или его не было)
        if workouts_done < tpw and (last_reminded is None or (now - last_reminded).days >= 2):
            text = (
                f"👋 {first_name}, добрый день!\n"
                f"На этой неделе вы запланировали {tpw} тренировок, а провели пока {workouts_done}.\n"
                f"Не желаете потренироваться сегодня? 🏋️"
            )
            try:
                await bot.send_message(user_id, text)
                # Обновляем время последнего напоминания
                async with db.pool.acquire() as conn:
                    await conn.execute(
                        'UPDATE users SET last_reminded = $1 WHERE user_id = $2',
                        now, user_id
                    )
            except Exception as e:
                logger.error(f"Не удалось отправить напоминание пользователю {user_id}: {e}")

def setup_scheduler(bot: Bot, db: Database):
    """Настраивает и запускает планировщик."""
    scheduler = AsyncIOScheduler()
    scheduler.add_job(check_workouts_and_remind, 'interval', hours=24, args=(bot, db))
    scheduler.start()
    logger.info("Планировщик напоминаний запущен.")