import requests
import logging
from config import YANDEX_FOLDER_ID, YANDEX_API_KEY

# Настраиваем логгер
logger = logging.getLogger(__name__)


def generate_workout(goal: str, level: str, inventory: str, duration: int, additional: str = "") -> str:
    """
    Генерирует тренировку через YandexGPT на основе параметров.
    Возвращает текст тренировки или сообщение об ошибке.
    """
    url = "https://llm.api.cloud.yandex.net/foundationModels/v1/completion"

    # Формируем промпт на основе параметров
    prompt = (
        f"Составь тренировку для {level} уровня, цель: {goal}. "
        f"Доступный инвентарь: {inventory}. Время: {duration} минут. "
        f"Дополнительные пожелания: {additional if additional else 'нет'}.\n"
        "Напиши подробную программу с разминкой, основными упражнениями и заминкой. "
        "Укажи количество подходов и повторений, технику выполнения. "
        "Тренировка должна быть безопасной и эффективной."
    )

    # Системное сообщение задаёт роль
    system_message = (
        "Ты — профессиональный фитнес-тренер с опытом в пауэрлифтинге. "
        "Твоя задача — составлять безопасные и эффективные тренировки для любых уровней подготовки. "
        "Структура ответа должна быть такой:\n"
        "1. Разминка (5-10 минут): упражнения для подготовки суставов и мышц.\n"
        "2. Основная часть: список упражнений с количеством подходов и повторений, техникой выполнения.\n"
        "3. Заминка (5-10 минут): растяжка, заминка.\n"
        "4. Советы: важные моменты по технике, дыханию, безопасности.\n"
        "Не используй markdown, просто текст. Ответ должен быть понятен новичку."
    )

    body = {
        "modelUri": f"gpt://{YANDEX_FOLDER_ID}/yandexgpt-lite",
        "completionOptions": {
            "stream": False,
            "temperature": 0.6,
            "maxTokens": 1000
        },
        "messages": [
            {"role": "system", "text": system_message},
            {"role": "user", "text": prompt}
        ]
    }

    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Api-Key {YANDEX_API_KEY}"
    }

    try:
        response = requests.post(url, headers=headers, json=body, timeout=30)
        response.raise_for_status()  # выбросит исключение при HTTP ошибке
        result = response.json()

        # Извлекаем текст ответа (путь может отличаться в зависимости от версии API)
        alternatives = result.get('result', {}).get('alternatives', [])
        if alternatives:
            answer = alternatives[0].get('message', {}).get('text', '')
            if answer:
                return answer
            else:
                logger.error("Пустой ответ от API")
                return "К сожалению, не удалось получить тренировку. Попробуйте позже."
        else:
            logger.error("Нет альтернатив в ответе: %s", result)
            return "Ошибка формата ответа от нейросети."

    except requests.exceptions.Timeout:
        logger.error("Timeout при запросе к YandexGPT")
        return "Превышено время ожидания ответа от нейросети. Попробуйте снова."
    except requests.exceptions.RequestException as e:
        logger.error("Ошибка запроса к YandexGPT: %s", e)
        if e.response is not None:
            logger.error("Статус: %s", e.response.status_code)
            logger.error("Тело ответа: %s", e.response.text)
        return f"Ошибка при обращении к нейросети: {e}"
    except Exception as e:
        logger.error("Неизвестная ошибка: %s", e)
        return "Произошла непредвиденная ошибка."