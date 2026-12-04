"""Точка сборки приложения: создание Dispatcher, регистрация роутеров и запуск.

Запуск:
    python -m app.main     # из корня проекта (рекомендуется)
    python app/main.py     # тоже работает — см. bootstrap ниже
"""

import os
import sys

# Bootstrap: позволяет запускать файл напрямую (`python app/main.py`).
# Добавляем корень проекта в sys.path, иначе импорты `from app...` не найдутся.
if __package__ in (None, ""):
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import asyncio  # noqa: E402
import logging  # noqa: E402

from aiogram import Bot, Dispatcher  # noqa: E402

from app.config import BOT_TOKEN
from app.db import init_db
from app.handlers import common, history, profile, reports, sessions, webapp

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
)

bot = Bot(token=BOT_TOKEN)


def create_dispatcher() -> Dispatcher:
    """Собрать Dispatcher и подключить все роутеры.

    Порядок подключения важен: общие команды идут первыми, чтобы
    FSM-хендлеры не перехватывали нажатия кнопок меню.
    """
    dp = Dispatcher()
    # Глобальный обработчик ошибок регистрируется на самом Dispatcher.
    dp.errors.register(common.errors_handler)

    dp.include_router(common.router)
    dp.include_router(profile.router)
    dp.include_router(sessions.router)
    dp.include_router(history.router)
    dp.include_router(reports.router)
    dp.include_router(webapp.router)
    return dp


dp = create_dispatcher()


async def run() -> None:
    init_db()
    print("Бот запущен...")
    await dp.start_polling(bot)


def main() -> None:
    asyncio.run(run())


if __name__ == "__main__":
    main()
