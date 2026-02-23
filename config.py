import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv('BOT_TOKEN')
YANDEX_FOLDER_ID = os.getenv('YANDEX_FOLDER_ID')
YANDEX_API_KEY = os.getenv('YANDEX_API_KEY')
DATABASE_URL = os.getenv('DATABASE_URL')
ADMIN_IDS = [int(x) for x in os.getenv('ADMIN_ID', '').split(',') if x]