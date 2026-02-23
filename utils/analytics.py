import logging
from datetime import datetime, timedelta
from typing import List, Dict, Any, Tuple
from database.db import Database

logger = logging.getLogger(__name__)


async def get_users_count(db: Database) -> int:
    """Общее количество пользователей."""
    async with db.pool.acquire() as conn:
        return await conn.fetchval("SELECT COUNT(*) FROM users")


async def get_workouts_count(db: Database) -> int:
    """Общее количество тренировок."""
    async with db.pool.acquire() as conn:
        return await conn.fetchval("SELECT COUNT(*) FROM workouts")


async def get_comments_count(db: Database) -> int:
    """Общее количество комментариев к тренировкам."""
    async with db.pool.acquire() as conn:
        return await conn.fetchval("SELECT COUNT(*) FROM workout_comments")


async def get_avg_rating(db: Database) -> float:
    """Средняя оценка тренировок (только где есть оценка)."""
    async with db.pool.acquire() as conn:
        val = await conn.fetchval("SELECT AVG(rating) FROM workouts WHERE rating IS NOT NULL")
        return round(val, 2) if val else 0.0


async def get_avg_age(db: Database) -> float:
    """Средний возраст пользователей (из preferences->>'age')."""
    async with db.pool.acquire() as conn:
        val = await conn.fetchval("SELECT AVG((preferences->>'age')::int) FROM users WHERE preferences ? 'age'")
        return round(val, 1) if val else 0.0


async def get_goals_distribution(db: Database) -> List[Tuple[str, int]]:
    """Распределение пользователей по целям (goal)."""
    async with db.pool.acquire() as conn:
        rows = await conn.fetch("SELECT preferences->>'goal' as goal, COUNT(*) as cnt FROM users GROUP BY goal")
        return [(row['goal'], row['cnt']) for row in rows if row['goal']]


async def get_top_exercises(db: Database, limit: int = 10) -> List[Tuple[str, int]]:
    """Топ упражнений по частоте использования."""
    async with db.pool.acquire() as conn:
        rows = await conn.fetch(f'''
            SELECT ex->>'name' as name, COUNT(*) as cnt
            FROM workouts, jsonb_array_elements(exercises_details) as ex
            GROUP BY name
            ORDER BY cnt DESC
            LIMIT {limit}
        ''')
        return [(row['name'], row['cnt']) for row in rows]


async def get_workouts_dynamics(db: Database, days: int = 30) -> List[Dict[str, Any]]:
    """Динамика тренировок за последние days дней (день -> количество)."""
    since = datetime.now() - timedelta(days=days)
    async with db.pool.acquire() as conn:
        rows = await conn.fetch('''
            SELECT DATE(created_at) as day, COUNT(*) as cnt
            FROM workouts
            WHERE created_at >= $1
            GROUP BY day
            ORDER BY day
        ''', since)
        return [{'day': row['day'].strftime('%Y-%m-%d'), 'count': row['cnt']} for row in rows]


async def get_recent_comments(db: Database, limit: int = 5) -> List[str]:
    """Последние комментарии пользователей."""
    async with db.pool.acquire() as conn:
        rows = await conn.fetch('''
            SELECT comment FROM workout_comments
            ORDER BY created_at DESC
            LIMIT $1
        ''', limit)
        return [row['comment'] for row in rows]


async def get_users_by_age_groups(db: Database) -> Dict[str, int]:
    """Распределение пользователей по возрастным группам (для гистограммы)."""
    async with db.pool.acquire() as conn:
        rows = await conn.fetch('''
            SELECT (preferences->>'age')::int as age FROM users WHERE preferences ? 'age'
        ''')
        ages = [r['age'] for r in rows if r['age'] is not None]
        groups = {
            '18-25': 0,
            '26-35': 0,
            '36-45': 0,
            '46-60': 0,
            '60+': 0
        }
        for a in ages:
            if a < 18:
                continue
            elif a <= 25:
                groups['18-25'] += 1
            elif a <= 35:
                groups['26-35'] += 1
            elif a <= 45:
                groups['36-45'] += 1
            elif a <= 60:
                groups['46-60'] += 1
            else:
                groups['60+'] += 1
        return groups


async def collect_full_analytics(db: Database) -> Dict[str, Any]:
    """
    Собирает все метрики для бизнес-советника.
    Возвращает словарь со следующими ключами:
        users_count, workouts_count, comments_count, avg_rating, avg_age,
        goals_dist, top_exercises, dynamics, recent_comments, age_groups
    """
    return {
        'users_count': await get_users_count(db),
        'workouts_count': await get_workouts_count(db),
        'comments_count': await get_comments_count(db),
        'avg_rating': await get_avg_rating(db),
        'avg_age': await get_avg_age(db),
        'goals_dist': await get_goals_distribution(db),
        'top_exercises': await get_top_exercises(db),
        'dynamics': await get_workouts_dynamics(db),
        'recent_comments': await get_recent_comments(db),
        'age_groups': await get_users_by_age_groups(db)
    }