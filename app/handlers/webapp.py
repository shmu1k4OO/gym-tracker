"""Обработчик данных, приходящих из веб-приложения (добавление подхода)."""

import asyncio
import json

from aiogram import F, Router, types

from app.analytics import build_webapp_url, calc_brzycki_1rm, invalidate_analytics
from app.config import is_allowed
from app.constants import EXERCISE_NAMES
from app.db import get_active_session_id, get_user_profile, insert_workout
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
        bodyweight = bool(data.get("bodyweight"))
        weight = float(str(data.get("weight", 0)).replace(",", "."))
        reps = int(float(str(data.get("reps", 0))))
    except (json.JSONDecodeError, TypeError, ValueError):
        await message.answer("⚠️ Ошибка: поля не могут быть пустыми, а значения должны быть числами.")
        return

    if exercise not in EXERCISE_NAMES:
        await message.answer("⚠️ Ошибка: неизвестное упражнение. Обнови приложение и попробуй снова.")
        return

    if reps <= 0:
        await message.answer("⚠️ Ошибка: количество повторений должно быть больше нуля.")
        return

    # Расчёт эффективной нагрузки.
    if bodyweight:
        # В поле weight приходит добавленное отягощение (может быть 0).
        added_weight = max(0.0, weight)
        profile = await asyncio.to_thread(get_user_profile, user_id)
        body_weight = profile[1] if profile and profile[1] else 0
        if body_weight <= 0:
            await message.answer(
                "⚠️ Чтобы записать упражнение с собственным весом, "
                "заполни профиль и укажи свой вес (👤 Мой профиль)."
            )
            return
        effective_weight = round(body_weight + added_weight, 1)
        is_bodyweight = 1
    else:
        if weight <= 0:
            await message.answer("⚠️ Ошибка: вес должен быть больше нуля.")
            return
        added_weight = 0.0
        effective_weight = weight
        is_bodyweight = 0

    active_session_id = await asyncio.to_thread(get_active_session_id, user_id)
    if not active_session_id:
        await message.answer("⚠️ Ошибка: нет активной тренировки. Начни тренировку перед добавлением подходов.")
        return

    est_1rm = calc_brzycki_1rm(weight=effective_weight, reps=reps)
    await asyncio.to_thread(
        insert_workout,
        active_session_id,
        exercise,
        effective_weight,
        reps,
        added_weight,
        is_bodyweight,
        est_1rm,
    )
    invalidate_analytics(user_id)

    ru_name = EXERCISE_NAMES.get(exercise, exercise)
    if is_bodyweight and added_weight > 0:
        weight_line = f"Вес: собственный + {added_weight:g} кг (итого {effective_weight:g} кг)"
    elif is_bodyweight:
        weight_line = f"Вес: собственный ({effective_weight:g} кг)"
    else:
        weight_line = f"Вес: {effective_weight:g} кг"

    url = await asyncio.to_thread(build_webapp_url, user_id)
    await message.answer(
        f"✅ Подход записан!\n"
        f"Упражнение: {ru_name}\n"
        f"{weight_line}\n"
        f"Повторения: {reps}",
        reply_markup=active_session_keyboard(url),
    )
