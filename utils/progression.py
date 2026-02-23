import logging
import re
from typing import List, Dict, Any, Optional
from collections import defaultdict

logger = logging.getLogger(__name__)

def analyze_history(workouts: List[Dict], goal: str) -> Dict[str, Any]:
    """
    Анализирует историю тренировок и выдаёт рекомендации по прогрессии.

    :param workouts: список последних тренировок пользователя (каждая содержит exercises_details)
    :param goal: цель пользователя (strength/mass/weight_loss/maintenance)
    :return: словарь рекомендаций {exercise_name: {"recommendation": str, "new_weight": float, "new_reps": str}}
    """
    if not workouts:
        return {}

    # Собираем статистику по каждому упражнению
    exercise_stats = defaultdict(list)
    for workout in workouts:
        details = workout.get('exercises_details')
        if not details:
            continue
        for ex in details:
            name = ex.get('name')
            if not name:
                continue
            sets = ex.get('sets', 0)
            reps_str = ex.get('reps', '')
            weight_str = ex.get('weight', '')
            rpe = ex.get('rpe')

            # Преобразуем rpe в число
            rpe_val = None
            if rpe:
                try:
                    rpe_val = int(rpe)
                except:
                    pass

            # Парсим повторения
            reps_num = None
            if reps_str:
                match = re.search(r'\d+', reps_str)
                if match:
                    reps_num = int(match.group())

            # Парсим вес
            weight_num = None
            if weight_str and 'собственный вес' not in weight_str.lower():
                match = re.search(r'(\d+(?:[.,]\d+)?)', weight_str)
                if match:
                    weight_num = float(match.group().replace(',', '.'))

            exercise_stats[name].append({
                'sets': sets,
                'reps': reps_num,
                'reps_str': reps_str,
                'weight': weight_num,
                'weight_str': weight_str,
                'rpe': rpe_val
            })

    recommendations = {}
    for ex_name, stats in exercise_stats.items():
        if len(stats) < 1:
            continue

        # Берём последнее выполнение
        last = stats[-1]
        # Можно также смотреть на предыдущие, чтобы оценить динамику
        prev = stats[-2] if len(stats) > 1 else None

        # Базовая рекомендация
        rec = ""
        new_weight = last.get('weight')
        new_reps = last.get('reps_str')

        # Логика в зависимости от цели
        if goal in ('strength', 'mass_gain'):
            if last['reps'] and last['reps'] >= 8 and last['rpe'] and last['rpe'] <= 8:
                # Есть запас по усилию – можно добавить нагрузку
                if last['weight'] and 'собственный вес' not in last['weight_str'].lower():
                    # Если есть отягощение, увеличиваем вес
                    increment = 2.5
                    new_weight = last['weight'] + increment
                    rec = f"Увеличьте вес на {increment} кг (до {new_weight:.1f} кг), сохраняя количество повторений {last['reps']}."
                else:
                    # Собственный вес – увеличиваем повторения
                    new_reps = min(last['reps'] + 2, 15)  # не больше 15
                    if new_reps > last['reps']:
                        rec = f"Увеличьте количество повторений до {new_reps} (диапазон {new_reps - 2}-{new_reps})."
                    else:
                        # Достигли максимума повторений – можно добавить подход или усложнить упражнение
                        rec = f"Повторения достигли максимума. Попробуйте усложнить упражнение (например, отжимания с ногами на возвышении) или добавьте ещё один подход."
                        # Здесь можно также изменить упражнение, но пока просто совет

        elif goal == 'weight_loss':
            # Для похудения акцент на объём и интенсивность
            if last['reps'] and last['reps'] < 15:
                new_reps = str(last['reps'] + 2) + '-15'
                rec = f"Увеличьте количество повторений до {new_reps} для повышения расхода калорий."
            else:
                rec = "Поддерживайте текущий объём, следите за техникой."

        else:  # maintenance
            rec = "Поддерживайте текущий уровень нагрузки, можно варьировать упражнения."

        recommendations[ex_name] = {
            'recommendation': rec,
            'new_weight': new_weight,
            'new_reps': new_reps
        }

    return recommendations