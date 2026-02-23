import logging
import json
import re
import requests
from datetime import datetime
from typing import List, Dict, Any
from config import YANDEX_FOLDER_ID, YANDEX_API_KEY

logger = logging.getLogger(__name__)

def extract_json(text: str) -> str | None:
    """Извлекает JSON из текста."""
    match = re.search(r'```json\s*(\{.*?\})\s*```', text, re.DOTALL)
    if match:
        return match.group(1)
    match = re.search(r'(\{.*\})', text, re.DOTALL)
    if match:
        return match.group(1)
    return None

def format_history(history: List[Dict]) -> str:
    """Форматирует историю тренировок для промпта."""
    if not history:
        return "История тренировок отсутствует."
    lines = []
    for i, w in enumerate(history[:3], 1):  # последние 3 тренировки
        date_str = w['created_at'].strftime('%Y-%m-%d') if w.get('created_at') else 'неизвестно'
        lines.append(f"Тренировка {i} ({date_str}):")
        for ex in w.get('exercises_details', [])[:5]:
            name = ex.get('name', '')
            sets = ex.get('sets', 0)
            reps = ex.get('reps', '')
            weight = ex.get('weight', '')
            lines.append(f"  - {name}: {sets} x {reps}, {weight}")
    return "\n".join(lines)

def generate_workout(context: Dict[str, Any]) -> Dict[str, Any]:
    """
    Генерирует тренировку на основе контекста.
    Контекст содержит:
        profile: словарь с полем gender, age, experience, goal, health_issues.text
        history: список последних тренировок
        all_exercises: список всех упражнений из БД
        inventory: строка с инвентарём (например, "Без инвентаря")
        duration: int минут
        additional: str доп. пожелания
        user_weights: словарь {exercise_id: вес} для учёта личных весов
    Возвращает словарь с ключами:
        text: отформатированный текст для пользователя
        exercises_details: список деталей упражнений
        exercise_ids: список id выбранных упражнений (для валидации)
    """
    profile = context.get('profile', {})
    history = context.get('history', [])
    all_exercises = context.get('all_exercises', [])
    inventory = context.get('inventory', 'Без инвентаря')
    duration = context.get('duration', 45)
    additional = context.get('additional', '')
    user_weights = context.get('user_weights', {})  # добавили

    # Подготовка данных о пользователе
    gender = "мужской" if profile.get('gender') == 'male' else "женский" if profile.get('gender') == 'female' else "не указан"
    age = profile.get('age', 'не указан')
    experience = profile.get('experience', 'средний')
    goal = profile.get('goal', 'maintenance')
    health_issues = profile.get('health_issues', {}).get('text', 'нет')

    goal_map = {
        'weight_loss': 'похудение',
        'mass_gain': 'набор массы',
        'maintenance': 'поддержание формы'
    }
    goal_ru = goal_map.get(goal, goal)

    # Группируем упражнения для промпта
    grouped = {}
    for ex in all_exercises:
        group = ex.get('group_name', 'другое')
        grouped.setdefault(group, []).append(ex)

    # Формируем текст со списком упражнений
    exercises_text = "Доступные упражнения (с характеристиками):\n"
    for group, ex_list in grouped.items():
        exercises_text += f"\n{group.upper()}:\n"
        for ex in ex_list[:10]:  # ограничим, чтобы не перегружать
            name = ex.get('name', '')
            equip = ', '.join(ex.get('equipment', []))
            body = ', '.join(ex.get('body_part', [])) if ex.get('body_part') else 'не указано'
            force = ex.get('force_type', '')
            rating = ex.get('rating', 3.0)
            exercises_text += f"  - {name} (инвентарь: {equip}, мышцы: {body}, тип: {force}, рейтинг: {rating})\n"

    # Формируем текст о личных весах
    weights_text = ""
    if user_weights:
        weights_text = "Известные веса пользователя:\n"
        # Здесь нужно сопоставить id с названиями. Можно передать в контексте дополнительный маппинг,
        # но пока просто покажем, что веса известны.
        # Для упрощения пропустим детали, AI сам будет использовать контекст.
        # Вместо этого можно добавить в промпт общую фразу.
        weights_text = "У пользователя есть сохранённые веса для некоторых упражнений. Учти это при составлении программы."

    # История
    history_text = format_history(history)

    # Системное сообщение (без подстановок, все инструкции)
    system_message = (
        "Ты — профессиональный фитнес-тренер с опытом в пауэрлифтинге. "
        "Твоя задача — составлять безопасные и эффективные тренировки для любых уровней подготовки. "
        "Учитывай данные пользователя, его историю, доступные упражнения и инвентарь. "
        "Программа должна быть сбалансированной (не дублировать группы мышц), учитывать противопоказания и прогрессию. "
        "Если в истории есть упражнения, старайся повышать нагрузку (вес или повторения) в пределах разумного. "
        "Выбирай упражнения из предложенного списка, но можешь комбинировать их по своему усмотрению. "
        "Для людей старше 40 лет избегай упражнений с осевой нагрузкой на позвоночник и суставы, отдавай предпочтение тренажёрам, контролируемым движениям, начинай с малых весов (50-60% от максимума) и постепенно увеличивай. "
        "Если в дополнительных пожеланиях указан акцент на определённую мышечную группу (например, упор на плечи, акцент на спину), то программа должна включать больше упражнений на эту группу (не менее 2-3), но сохранять баланс остальных групп. "
        "Для каждого упражнения укажи подходы (sets), повторения (reps), вес (weight), и RPE (от 1 до 10, опционально). "
        "Верни результат строго в формате JSON без лишних пояснений:\n"
        "{\n"
        '  "warmup": "текст разминки",\n'
        '  "exercises": [\n'
        '    {\n'
        '      "name": "Название упражнения",\n'
        '      "sets": число,\n'
        '      "reps": "диапазон или число",\n'
        '      "weight": "текст (например \'50 кг\' или \'собственный вес\')",\n'
        '      "rpe": число (1-10)\n'
        '    }\n'
        "  ],\n"
        '  "cooldown": "текст заминки",\n'
        '  "tips": "дополнительные советы"\n'
        "}\n"
        "ВСЕ названия упражнений, текст разминки, заминки и советов должны быть на РУССКОМ языке."
    )

    user_prompt = (
        f"Данные пользователя:\n"
        f"- Пол: {gender}\n"
        f"- Возраст: {age}\n"
        f"- Опыт: {experience}\n"
        f"- Цель: {goal_ru}\n"
        f"- Противопоказания/проблемы со здоровьем: {health_issues}\n"
        f"- Доступный инвентарь: {inventory}\n"
        f"- Время тренировки: {duration} минут\n"
        f"- Дополнительные пожелания: {additional if additional else 'нет'}\n"
        f"- {weights_text}\n\n"
        f"История последних тренировок:\n{history_text}\n\n"
        f"{exercises_text}\n\n"
        "Составь программу тренировки, выбери 4-6 упражнений, учитывая всё вышесказанное."
    )

    body = {
        "modelUri": f"gpt://{YANDEX_FOLDER_ID}/yandexgpt-lite",
        "completionOptions": {
            "stream": False,
            "temperature": 0.7,
            "maxTokens": 2000
        },
        "messages": [
            {"role": "system", "text": system_message},
            {"role": "user", "text": user_prompt}
        ]
    }

    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Api-Key {YANDEX_API_KEY}"
    }

    try:
        response = requests.post(url="https://llm.api.cloud.yandex.net/foundationModels/v1/completion",
                                  headers=headers, json=body, timeout=40)
        response.raise_for_status()
        result = response.json()
        alternatives = result.get('result', {}).get('alternatives', [])
        if not alternatives:
            logger.error("Нет альтернатив в ответе")
            return {"text": "Ошибка: пустой ответ от нейросети", "exercises_details": [], "exercise_ids": []}

        answer = alternatives[0].get('message', {}).get('text', '')
        if not answer:
            return {"text": "Ошибка: пустой ответ от нейросети", "exercises_details": [], "exercise_ids": []}

        logger.info(f"Сырой ответ от AI: {answer}")

        json_str = extract_json(answer)
        if not json_str:
            logger.error("Не удалось найти JSON в ответе")
            return {"text": answer, "exercises_details": [], "exercise_ids": []}

        try:
            data = json.loads(json_str)
        except json.JSONDecodeError as e:
            logger.error(f"Ошибка парсинга JSON: {e}")
            return {"text": answer, "exercises_details": [], "exercise_ids": []}

        required_keys = ('warmup', 'exercises', 'cooldown', 'tips')
        if not all(k in data for k in required_keys):
            logger.warning(f"JSON не содержит всех полей: {data.keys()}")
            return {"text": answer, "exercises_details": [], "exercise_ids": []}

        # Формируем красивый текст для пользователя
        text = f"🔥 <b>Разминка</b>\n{data['warmup']}\n\n"
        text += "<b>🏋️ Основные упражнения</b>\n"
        exercises_details = []
        exercise_ids = []
        for ex in data['exercises']:
            name = ex.get('name', '')
            sets = ex.get('sets', '?')
            reps = ex.get('reps', '?')
            weight = ex.get('weight', '')
            rpe = ex.get('rpe', None)
            weight_str = f", {weight}" if weight else ""
            text += f"• <b>{name}</b>: {sets} x {reps}{weight_str}\n"
            exercises_details.append({
                'name': name,
                'sets': sets,
                'reps': reps,
                'weight': weight,
                'rpe': rpe
            })
            # Поиск ID упражнения по имени (можно улучшить позже)
            exercise_ids.append(None)

        text += f"\n🧘 <b>Заминка</b>\n{data['cooldown']}\n\n"
        text += f"💡 <b>Советы</b>\n{data['tips']}"

        return {
            "text": text,
            "exercises_details": exercises_details,
            "exercise_ids": exercise_ids
        }

    except requests.exceptions.RequestException as e:
        logger.error(f"Ошибка запроса к YandexGPT: {e}")
        return {"text": f"Ошибка соединения: {e}", "exercises_details": [], "exercise_ids": []}
    except Exception as e:
        logger.error(f"Неизвестная ошибка: {e}")
        return {"text": f"Произошла ошибка: {e}", "exercises_details": [], "exercise_ids": []}