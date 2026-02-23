import requests
import json
import logging
from config import YANDEX_FOLDER_ID, YANDEX_API_KEY

logger = logging.getLogger(__name__)

def generate_business_advice(data: dict) -> str:
    goals_str = json.dumps(data.get('goals_dist', []), ensure_ascii=False)
    top_ex_str = json.dumps(data.get('top_exercises', []), ensure_ascii=False)
    dynamics_str = json.dumps(data.get('dynamics', []), ensure_ascii=False)
    comments_str = json.dumps(data.get('recent_comments', []), ensure_ascii=False)
    age_groups_str = json.dumps(data.get('age_groups', {}), ensure_ascii=False)

    prompt = f"""
Ты бизнес-аналитик фитнес-приложения. Проанализируй следующие данные и дай развёрнутые рекомендации по улучшению продукта, монетизации, удержанию пользователей, добавлению новых функций.

ОТВЕТ ОФОРМИ В ВИДЕ КРАСИВОГО ТЕКСТА ДЛЯ TELEGRAM:
- Каждый пункт начинай с эмодзи (например, 📊, 💡, ⚠️, ✅, 🔥).
- Разбей ответ на логические блоки: Анализ текущей ситуации, Рекомендации по продукту, Рекомендации по маркетингу, Риски, Итог.
- Используй понятные заголовки блоков (можно жирным, но без markdown, просто текст).
- НЕ ИСПОЛЬЗУЙ MARKDOWN (**, __), только обычный текст и эмодзи.
- Если нужно перечислить несколько пунктов внутри блока, используй дефисы или эмодзи.

Данные:
- Всего пользователей: {data.get('users_count', 0)}
- Всего тренировок: {data.get('workouts_count', 0)}
- Всего комментариев: {data.get('comments_count', 0)}
- Средняя оценка тренировок: {data.get('avg_rating', 'нет')}
- Средний возраст пользователей: {data.get('avg_age', 'нет')}
- Распределение по целям: {goals_str}
- Топ-10 упражнений: {top_ex_str}
- Динамика тренировок за последние 30 дней (день - количество): {dynamics_str}
- Последние комментарии пользователей: {comments_str}
- Возрастные группы: {age_groups_str}

Напиши подробный аналитический отчёт с рекомендациями.
"""
    url = "https://llm.api.cloud.yandex.net/foundationModels/v1/completion"
    headers = {"Authorization": f"Api-Key {YANDEX_API_KEY}", "Content-Type": "application/json"}
    body = {
        "modelUri": f"gpt://{YANDEX_FOLDER_ID}/yandexgpt-lite",
        "completionOptions": {"stream": False, "temperature": 0.5, "maxTokens": 2000},
        "messages": [
            {"role": "system", "text": "Ты бизнес-аналитик. Отвечай обычным текстом с эмодзи, без markdown."},
            {"role": "user", "text": prompt}
        ]
    }
    try:
        response = requests.post(url, headers=headers, json=body, timeout=30)
        response.raise_for_status()
        result = response.json()
        return result['result']['alternatives'][0]['message']['text']
    except Exception as e:
        logger.error(f"AI advice error: {e}")
        return "Не удалось сгенерировать рекомендации."

def generate_analytics_comment(data_description: str) -> str:
    url = "https://llm.api.cloud.yandex.net/foundationModels/v1/completion"
    prompt = (
        f"На основе следующих данных: {data_description}\n"
        "Составь краткий аналитический комментарий (2-3 предложения) на русском языке, "
        "который можно было бы показать в админской панели. Укажи ключевые тенденции, "
        "сделай выводы, возможно дай рекомендации. ОТВЕЧАЙ ОБЫЧНЫМ ТЕКСТОМ, можно использовать эмодзи, НО БЕЗ MARKDOWN."
    )
    body = {
        "modelUri": f"gpt://{YANDEX_FOLDER_ID}/yandexgpt-lite",
        "completionOptions": {"stream": False, "temperature": 0.5, "maxTokens": 200},
        "messages": [
            {"role": "system", "text": "Ты аналитик данных в фитнес-приложении. Отвечай кратко, обычным текстом, без markdown."},
            {"role": "user", "text": prompt}
        ]
    }
    headers = {"Content-Type": "application/json", "Authorization": f"Api-Key {YANDEX_API_KEY}"}
    try:
        resp = requests.post(url, headers=headers, json=body, timeout=15)
        resp.raise_for_status()
        result = resp.json()
        text = result['result']['alternatives'][0]['message']['text']
        return text
    except Exception as e:
        logger.error(f"AI analytics error: {e}")
        return "Не удалось сгенерировать комментарий."