"""Сборка клавиатур бота."""

from aiogram.types import KeyboardButton, ReplyKeyboardMarkup, WebAppInfo


def main_menu_keyboard() -> ReplyKeyboardMarkup:
    """Главное меню (нет активной тренировки)."""
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="▶️ Начать тренировку")],
            [KeyboardButton(text="📊 Моя история")],
            [KeyboardButton(text="👤 Мой профиль")],
        ],
        resize_keyboard=True,
    )


def active_session_keyboard(webapp_url: str) -> ReplyKeyboardMarkup:
    """Меню активной тренировки с кнопкой веб-приложения."""
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="💪 Добавить подход", web_app=WebAppInfo(url=webapp_url))],
            [KeyboardButton(text="⏹ Завершить тренировку")],
        ],
        resize_keyboard=True,
    )


def session_name_keyboard(date_text: str) -> ReplyKeyboardMarkup:
    """Клавиатура ввода названия тренировки (с подстановкой текущей даты)."""
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text=date_text)]],
        resize_keyboard=True,
        one_time_keyboard=True,
    )
