"""Конфигурация бота: переменные окружения и общие константы."""

import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")
if not BOT_TOKEN:
    raise ValueError("BOT_TOKEN is not set in environment variables or .env file")

# Корень проекта (папка, в которой лежит пакет app/).
BASE_DIR = Path(__file__).resolve().parent.parent


def _resolve_db_path() -> Path:
    """Путь к БД. Переопределяется переменной окружения DB_PATH.

    По умолчанию — ``fitness.db`` в корне проекта (рядом с папкой app/).
    Относительный DB_PATH считается от корня проекта, например:
    ``DB_PATH=app/fitness.db`` положит базу внутрь папки app/.
    """
    env_path = os.getenv("DB_PATH")
    if not env_path:
        return BASE_DIR / "fitness.db"
    path = Path(env_path)
    return path if path.is_absolute() else BASE_DIR / path


# Абсолютный путь к БД: относительный путь зависел бы от рабочей директории,
# и при запуске из другой папки создавалась бы пустая база.
DB_PATH = _resolve_db_path()

# Папка для сохранения графиков аналитических отчётов (PNG).
CHARTS_DIR = BASE_DIR / "charts"

ALLOWED_USERS = [
    620662427, 820377256, 790778656, 653728795, 1915845055, 1002240554900,
    1106665883, 662211080, 657249574, 2101539656, 1012533563, 1997944243,
]

# ?v= — кэш-бастер. Меняйте номер при обновлении index.html,
# иначе Telegram может отдавать закэшированную старую версию веб-приложения.
WEBAPP_URL = "https://shmu14kvpn.ru/index.html?v=7"


def is_allowed(user_id: int) -> bool:
    """Проверить, входит ли пользователь в белый список."""
    return user_id in ALLOWED_USERS
