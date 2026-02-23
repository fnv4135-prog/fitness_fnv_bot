import asyncpg
import json
import logging
from typing import List, Dict
from datetime import datetime


from config import DATABASE_URL

logger = logging.getLogger(__name__)

class Database:
    def __init__(self):
        self.pool = None

    async def create_pool(self):
        """Создаёт пул соединений при старте бота."""
        self.pool = await asyncpg.create_pool(dsn=DATABASE_URL, min_size=1, max_size=10)

    async def close(self):
        """Закрывает пул при остановке."""
        if self.pool:
            await self.pool.close()

    # ----- Пользователи -----
    async def add_user(self, user_id: int, username: str = None, first_name: str = None):
        """Добавляет пользователя, если его нет."""
        async with self.pool.acquire() as conn:
            await conn.execute('''
                INSERT INTO users (user_id, username, first_name)
                VALUES ($1, $2, $3)
                ON CONFLICT (user_id) DO NOTHING
            ''', user_id, username, first_name)

    async def update_last_activity(self, user_id: int):
        """Обновляет время последней активности."""
        async with self.pool.acquire() as conn:
            await conn.execute('''
                UPDATE users SET last_activity = NOW() WHERE user_id = $1
            ''', user_id)

    async def save_user_profile(self, user_id: int, profile_data: dict):
        """Сохраняет профиль пользователя (словарь в поле preferences)."""
        profile_json = json.dumps(profile_data, ensure_ascii=False)
        async with self.pool.acquire() as conn:
            result = await conn.execute('''
                UPDATE users SET preferences = $1 WHERE user_id = $2
            ''', profile_json, user_id)
            if result == "UPDATE 0":
                await conn.execute('''
                    INSERT INTO users (user_id, preferences) VALUES ($1, $2)
                ''', user_id, profile_json)

    async def get_user_profile(self, user_id: int) -> dict:
        """Возвращает профиль пользователя (поле preferences) или пустой словарь."""
        async with self.pool.acquire() as conn:
            row = await conn.fetchval('SELECT preferences FROM users WHERE user_id = $1', user_id)
            if row is None:
                return {}
            if isinstance(row, str):
                try:
                    return json.loads(row)
                except json.JSONDecodeError:
                    logger.error(f"Не удалось распарсить профиль пользователя {user_id}: {row}")
                    return {}
            return dict(row) if row else {}

    # ----- Тренировки -----
    async def save_workout(self, user_id: int, goal: str, level: str, inventory: str, duration: int,
                           additional: str, response: str, exercises_details: list = None) -> int:
        """Сохраняет тренировку и возвращает её ID."""
        async with self.pool.acquire() as conn:
            if exercises_details is not None:
                exercises_details_json = json.dumps(exercises_details, ensure_ascii=False)
            else:
                exercises_details_json = None
            row = await conn.fetchrow('''
                INSERT INTO workouts 
                (user_id, goal, level, inventory, duration, additional, response, exercises_details)
                VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
                RETURNING id
            ''', user_id, goal, level, inventory, duration, additional, response, exercises_details_json)
            return row['id']

    async def get_user_workouts(self, user_id: int, limit: int = 10):
        """Возвращает последние тренировки пользователя с десериализацией exercises_details."""
        async with self.pool.acquire() as conn:
            rows = await conn.fetch('''
                SELECT id, goal, level, inventory, duration, additional, created_at, response, exercises_details
                FROM workouts
                WHERE user_id = $1
                ORDER BY created_at DESC
                LIMIT $2
            ''', user_id, limit)
            result = []
            for row in rows:
                record = dict(row)
                if record.get('exercises_details') and isinstance(record['exercises_details'], str):
                    try:
                        record['exercises_details'] = json.loads(record['exercises_details'])
                    except json.JSONDecodeError:
                        record['exercises_details'] = []
                result.append(record)
            return result

    async def get_user_weights(self, user_id: int) -> dict:
        """Возвращает словарь {exercise_id: weight_kg} для пользователя."""
        async with self.pool.acquire() as conn:
            rows = await conn.fetch('''
                SELECT exercise_id, weight_kg FROM user_exercise_weights WHERE user_id = $1
            ''', user_id)
            return {row['exercise_id']: row['weight_kg'] for row in rows}
    # ----- Статистика -----
    async def get_stats(self):
        """Возвращает словарь со статистикой: всего пользователей, тренировок, средняя оценка."""
        async with self.pool.acquire() as conn:
            users_count = await conn.fetchval('SELECT COUNT(*) FROM users')
            workouts_count = await conn.fetchval('SELECT COUNT(*) FROM workouts')
            avg_rating = await conn.fetchval('SELECT AVG(rating) FROM workouts WHERE rating IS NOT NULL')
            avg_rating = round(avg_rating, 2) if avg_rating else None
            goals_stats = await conn.fetch('''
                SELECT goal, COUNT(*) 
                FROM workouts 
                GROUP BY goal 
                ORDER BY COUNT(*) DESC
            ''')
            return {
                'users_count': users_count,
                'workouts_count': workouts_count,
                'avg_rating': avg_rating,
                'goals_stats': [(row['goal'], row['count']) for row in goals_stats]
            }

    # ----- Упражнения -----
    async def get_exercise_name(self, exercise_id: int) -> str:
        """Возвращает название упражнения по его ID."""
        async with self.pool.acquire() as conn:
            name = await conn.fetchval('SELECT name FROM exercises WHERE id = $1', exercise_id)
            return name if name else "Упражнение"

    async def get_all_exercises(self) -> List[Dict]:
        """Возвращает список всех упражнений с полными характеристиками."""
        async with self.pool.acquire() as conn:
            rows = await conn.fetch('SELECT * FROM exercises ORDER BY name')
            return [dict(row) for row in rows]

    # ----- Напоминания -----
    async def count_workouts_since(self, user_id: int, since: datetime) -> int:
        async with self.pool.acquire() as conn:
            return await conn.fetchval('''
                SELECT COUNT(*) FROM workouts WHERE user_id = $1 AND created_at >= $2
            ''', user_id, since)

    async def get_remaining_free_trials(self, user_id: int) -> int:
        """Возвращает количество оставшихся бесплатных тренировок (максимум 3)."""
        async with self.pool.acquire() as conn:
            used = await conn.fetchval('SELECT free_trials_used FROM users WHERE user_id = $1', user_id)
            if used is None:
                return 3
            return max(0, 3 - used)

    async def get_weekly_workouts_count(self, user_id: int) -> int:
        """Возвращает количество тренировок пользователя за текущую неделю (с понедельника)."""
        from datetime import datetime, timedelta
        now = datetime.now()
        start_of_week = now - timedelta(days=now.weekday())
        async with self.pool.acquire() as conn:
            return await conn.fetchval('''
                SELECT COUNT(*) FROM workouts 
                WHERE user_id = $1 AND created_at >= $2
            ''', user_id, start_of_week)