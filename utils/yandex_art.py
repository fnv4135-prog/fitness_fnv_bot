import aiohttp
import asyncio
import base64
import logging
from config import YANDEX_FOLDER_ID, YANDEX_API_KEY

logger = logging.getLogger(__name__)

async def generate_image(prompt: str) -> bytes | None:
    """
    Отправляет запрос на генерацию изображения в YandexART,
    ожидает завершения и возвращает байты изображения (JPEG) или None при ошибке.
    """
    url = "https://llm.api.cloud.yandex.net/foundationModels/v1/imageGenerationAsync"
    headers = {
        "Authorization": f"Api-Key {YANDEX_API_KEY}",
        "Content-Type": "application/json"
    }
    body = {
        "modelUri": f"art://{YANDEX_FOLDER_ID}/yandex-art/latest",
        "messages": [
            {
                "text": prompt,
                "weight": 1
            }
        ]
    }

    try:
        async with aiohttp.ClientSession() as session:
            # Отправляем задание
            async with session.post(url, headers=headers, json=body) as resp:
                if resp.status != 200:
                    error_text = await resp.text()
                    logger.error(f"YandexART create task error: {resp.status}, {error_text}")
                    return None
                data = await resp.json()
                operation_id = data.get('id')
                if not operation_id:
                    logger.error("YandexART: no operation_id in response")
                    return None

            # Опрашиваем статус
            status_url = f"https://llm.api.cloud.yandex.net/operations/{operation_id}"
            for attempt in range(30):
                await asyncio.sleep(1)
                async with session.get(status_url, headers=headers) as resp:
                    if resp.status != 200:
                        continue
                    data = await resp.json()
                    if data.get('done'):
                        response = data.get('response', {})
                        # Проверяем разные возможные форматы ответа
                        if 'image' in response:
                            # Base64-encoded image
                            base64_str = response['image']
                            try:
                                image_bytes = base64.b64decode(base64_str)
                                return image_bytes
                            except Exception as e:
                                logger.error(f"Failed to decode base64 image: {e}")
                                return None
                        elif 'images' in response and response['images']:
                            # Если вернули ссылку (маловероятно, но оставим)
                            image_url = response['images'][0]
                            # Скачиваем по ссылке
                            async with session.get(image_url) as img_resp:
                                if img_resp.status == 200:
                                    return await img_resp.read()
                                else:
                                    logger.error(f"Failed to download image from {image_url}")
                                    return None
                        else:
                            logger.error("YandexART: no image in response")
                            logger.error(f"Response keys: {response.keys()}")
                            return None
            logger.error("YandexART: timeout waiting for image")
            return None
    except Exception as e:
        logger.exception(f"YandexART exception: {e}")
        return None