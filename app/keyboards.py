"""Сборка клавиатур бота."""

from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardMarkup,
    WebAppInfo,
)

from app.constants import CATEGORY_SLUGS, LEVELS


def main_menu_keyboard() -> ReplyKeyboardMarkup:
    """Главное меню (нет активной тренировки)."""
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="▶️ Начать тренировку")],
            [KeyboardButton(text="📊 Моя история")],
            [KeyboardButton(text="📈 Прогресс")],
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


def level_keyboard() -> InlineKeyboardMarkup:
    """Выбор уровня подготовки атлета (категориальный признак для ML)."""
    icons = {"novice": "🟢", "intermediate": "🟡", "advanced": "🔴"}
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=f"{icons.get(code, '•')} {label}",
                    callback_data=f"set_level_{code}",
                )
            ]
            for code, label in LEVELS.items()
        ]
    )


def rpe_keyboard() -> InlineKeyboardMarkup:
    """Оценка утомляемости после тренировки (1..10) + пропуск."""
    rows = [
        [
            InlineKeyboardButton(text=str(i), callback_data=f"rpe_{i}")
            for i in range(start, start + 5)
        ]
        for start in (1, 6)
    ]
    rows.append([InlineKeyboardButton(text="Пропустить", callback_data="rpe_skip")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def progress_category_keyboard() -> InlineKeyboardMarkup:
    """Выбор мышечной группы для анализа тренда (Функция 4)."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=category, callback_data=f"rep:cat:{slug}")]
            for category, slug in CATEGORY_SLUGS.items()
        ]
    )


def progress_period_keyboard(slug: str) -> InlineKeyboardMarkup:
    """Выбор периода анализа тренда."""
    periods = [("1 месяц", 30), ("3 месяца", 90), ("6 месяцев", 180), ("Всё время", 3650)]
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=label, callback_data=f"rep:per:{slug}:{days}")]
            for label, days in periods
        ]
    )
