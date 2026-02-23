import logging
from typing import List, Dict, Optional
from database.db import Database

logger = logging.getLogger(__name__)


async def select_exercises(
    db: Database,
    goal: str,
    level: str,
    equipment: List[str],
    contraindications: List[str] = None,
    duration: int = 45,  # добавляем длительность
) -> List[Dict]:
    """
    Выбирает упражнения сбалансированно по группам мышц.
    Количество упражнений зависит от длительности тренировки.
    """
    if contraindications is None:
        contraindications = []

    # Определяем количество упражнений в зависимости от времени
    if duration < 30:
        count = 4
    elif duration < 45:
        count = 5
    else:
        count = 6

    # Преобразуем оборудование
    equipment_map = {
        'Без инвентаря': ['вес тела'],
        'Гантели': ['гантели'],
        'Штанга': ['штанга'],
        'Тренажёры': ['тренажёр']
    }
    allowed_equipment = set()
    for item in equipment:
        allowed_equipment.update(equipment_map.get(item, []))

    # Формируем запрос для получения всех подходящих упражнений
    async with db.pool.acquire() as conn:
        params = []
        conditions = []

        # Фильтр по оборудованию
        if allowed_equipment:
            conditions.append(f"equipment && ${len(params)+1}::text[]")
            params.append(list(allowed_equipment))

        # Фильтр по противопоказаниям
        if contraindications:
            conditions.append("NOT (contraindications && $" + str(len(params)+1) + ")")
            params.append(contraindications)

        # Фильтр по уровню (для новичков только базовые)
        if level == 'Новичок':
            conditions.append("difficulty = $" + str(len(params)+1))
            params.append('базовое')

        where_clause = " WHERE " + " AND ".join(conditions) if conditions else ""
        query = f"SELECT * FROM exercises {where_clause}"
        rows = await conn.fetch(query, *params)
        all_exercises = [dict(row) for row in rows]

    if not all_exercises:
        return []

    # Группируем упражнения по group_name
    groups = {
        'жимовые': [],
        'тяговые': [],
        'приседания': [],
        'кора': [],
        'кардио': [],
        'сгибания': [],
        'разгибания': [],
        # можно добавить другие группы
    }
    for ex in all_exercises:
        g = ex['group_name']
        if g in groups:
            groups[g].append(ex)

    # Определяем, сколько упражнений брать из каждой группы
    selected = []
    # Приоритетные группы, из которых обязательно берём хотя бы по одному
    priority_groups = ['жимовые', 'тяговые', 'приседания']
    # Остальные группы — дополнительные
    other_groups = [g for g in groups if g not in priority_groups and groups[g]]

    # Сначала берём по одному из приоритетных групп (если есть)
    import random
    for group in priority_groups:
        if groups[group]:
            ex = random.choice(groups[group])
            selected.append(ex)
            # Удаляем выбранное, чтобы не выбрать повторно
            groups[group].remove(ex)

    # Если осталось место, добираем из других групп
    remaining = count - len(selected)
    if remaining > 0:
        all_remaining = []
        for group in other_groups:
            all_remaining.extend(groups[group])
        # Также добавляем оставшиеся из приоритетных групп
        for group in priority_groups:
            all_remaining.extend(groups[group])
        if all_remaining:
            random.shuffle(all_remaining)
            selected.extend(all_remaining[:remaining])

    return selected[:count]