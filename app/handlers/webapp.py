"""Обработчик данных, приходящих из веб-приложения (добавление подхода)."""

import asyncio
import json

from aiogram import F, Router, types

from app.analytics import build_webapp_url, invalidate_analytics
from app.config import is_allowed
from app.constants import EXERCISE_NAMES
from app.db import get_active_session_id, insert_workout
from app.keyboards import active_session_keyboard

router = Router(name="webapp")


@router.message(F.web_app_data)
async def web_app_data_handler(message: types.Message) -> None:
    user_id = message.from_user.id
    if not is_allowed(user_id):
        return

    raw_data = message.web_app_data.data
    try:
        data = json.loads(raw_data)
        exercise = str(data.get("exercise", "")).strip()
        weight = float(str(data.get("weight", 0)).replace(",", "."))
        reps = int(float(str(data.get("reps", 0))))
    except (json.JSONDecodeError, TypeError, ValueError):
        await message.answer("⚠️ Ошибка: поля не могут быть пустыми, а значения должны быть числами.")
        return

    if exercise not in EXERCISE_NAMES:
        await message.answer("⚠️ Ошибка: неизвестное упражнение. Обнови приложение и попробуй снова.")
        return

    if weight <= 0 or reps <= 0:
        await message.answer("⚠️ Ошибка: вес и количество повторений должны быть больше нуля.")
        return

    active_session_id = await asyncio.to_thread(get_active_session_id, user_id)
    if not active_session_id:
        await message.answer("⚠️ Ошибка: нет активной тренировки. Начни тренировку перед добавлением подходов.")
        return

    await asyncio.to_thread(insert_workout, active_session_id, exercise, weight, reps)
    invalidate_analytics(user_id)

    ru_name = EXERCISE_NAMES.get(exercise, exercise)
    url = await asyncio.to_thread(build_webapp_url, user_id)

    await message.answer(
        f"✅ Подход записан!\n"
        f"Упражнение: {ru_name}\n"
        f"Вес: {weight:g} кг\n"
        f"Повторения: {reps}",
        reply_markup=active_session_keyboard(url),
    )
