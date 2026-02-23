import matplotlib.pyplot as plt
import io
from typing import List, Tuple
from collections import Counter
from datetime import datetime, timedelta
from database.db import Database

plt.switch_backend('Agg')  # отключаем GUI для серверного окружения


async def get_age_distribution(db: Database) -> List[int]:
    """Возвращает список возрастов всех пользователей (из preferences->>'age')."""
    async with db.pool.acquire() as conn:
        rows = await conn.fetch("SELECT preferences->>'age' as age FROM users WHERE preferences ? 'age'")
        ages = []
        for row in rows:
            age = row['age']
            if age and age.isdigit():
                ages.append(int(age))
        return ages


def plot_age_histogram(ages: List[int]) -> io.BytesIO:
    """Строит гистограмму возрастов и возвращает BytesIO с изображением."""
    plt.figure(figsize=(10, 6))
    plt.hist(ages, bins=range(10, 100, 5), edgecolor='black', alpha=0.7, color='skyblue')
    plt.title('Распределение пользователей по возрасту')
    plt.xlabel('Возраст')
    plt.ylabel('Количество')
    plt.grid(True, linestyle='--', alpha=0.5)

    buf = io.BytesIO()
    plt.savefig(buf, format='png', dpi=100)
    buf.seek(0)
    plt.close()
    return buf


async def get_workouts_dynamics(db: Database, days: int = 30) -> Tuple[List[str], List[int]]:
    """Возвращает данные для графика: даты (последние days дней) и количество тренировок по дням."""
    start_date = datetime.now() - timedelta(days=days)
    async with db.pool.acquire() as conn:
        rows = await conn.fetch(
            "SELECT DATE(created_at) as day, COUNT(*) as cnt FROM workouts WHERE created_at >= $1 GROUP BY day ORDER BY day",
            start_date
        )
        dates = [row['day'].strftime('%Y-%m-%d') for row in rows]
        counts = [row['cnt'] for row in rows]
    return dates, counts


def plot_workouts_line(dates: List[str], counts: List[int]) -> io.BytesIO:
    """Строит линейный график тренировок по дням."""
    plt.figure(figsize=(12, 6))
    plt.plot(dates, counts, marker='o', linestyle='-', color='b', linewidth=2, markersize=6)
    plt.title('Динамика тренировок за последние 30 дней')
    plt.xlabel('Дата')
    plt.ylabel('Количество тренировок')
    plt.xticks(rotation=45)
    plt.grid(True, linestyle='--', alpha=0.5)
    plt.tight_layout()

    buf = io.BytesIO()
    plt.savefig(buf, format='png', dpi=100)
    buf.seek(0)
    plt.close()
    return buf


async def get_goal_distribution(db) -> dict:
    """Возвращает словарь {цель: количество пользователей}."""
    async with db.pool.acquire() as conn:
        rows = await conn.fetch("SELECT preferences->>'goal' as goal, COUNT(*) as cnt FROM users GROUP BY goal")
        return {row['goal']: row['cnt'] for row in rows if row['goal']}

def plot_goal_pie(goal_counts: dict) -> io.BytesIO:
    """Строит круговую диаграмму целей."""
    plt.figure(figsize=(8, 8))
    labels = list(goal_counts.keys())
    sizes = list(goal_counts.values())
    plt.pie(sizes, labels=labels, autopct='%1.1f%%', startangle=90)
    plt.title('Распределение пользователей по целям')
    plt.axis('equal')
    buf = io.BytesIO()
    plt.savefig(buf, format='png', dpi=100)
    buf.seek(0)
    plt.close()
    return buf