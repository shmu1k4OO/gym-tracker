"""Обработчики истории тренировок."""

import asyncio

from aiogram import F, Router, types
from aiogram.fsm.context import FSMContext
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from app.config import is_allowed
from app.constants import EXERCISE_NAMES
from app.db import get_session_info, get_session_workouts, get_user_sessions

router = Router(name="history")


@router.message(F.text == "📊 Моя история")
async def history_handler(message: types.Message, state: FSMContext) -> None:
    await state.clear()
    if not is_allowed(message.from_user.id):
        return

    sessions = await asyncio.to_thread(get_user_sessions, message.from_user.id)
    if not sessions:
        await message.answer("Твоя история записей пуста!")
        return

    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=f"🏋️‍♂️ {name} ({start_time[:10]})",
                    callback_data=f"show_session_{s_id}",
                )
            ]
            for s_id, name, start_time in sessions
        ]
    )

    await message.answer(
        "📚 <b>Твои последние тренировки:</b>\nВыбери нужную для просмотра деталей.",
        reply_markup=kb,
        parse_mode="HTML",
    )


@router.callback_query(F.data.startswith("show_session_"))
async def show_session_details(callback: types.CallbackQuery) -> None:
    if not is_allowed(callback.from_user.id):
        await callback.answer()
        return

    session_id = int(callback.data.split("_")[2])
    session_info = await asyncio.to_thread(get_session_info, session_id)

    if not session_info:
        await callback.answer("Ошибка: Тренировка не найдена", show_alert=True)
        return

    workouts = await asyncio.to_thread(get_session_workouts, session_id)
    name, start_time = session_info
    date_str = start_time[:10]

    if not workouts:
        response = f"📋 <b>Тренировка: {name}</b>\n📅 {date_str}\n\n<i>Подходов не найдено.</i>"
    else:
        response = f"📋 <b>Тренировка: {name}</b>\n📅 {date_str}\n\n<b>Подходы:</b>\n"
        for exercise_id, weight, reps, est_1rm in workouts:
            ru_name = EXERCISE_NAMES.get(exercise_id, exercise_id)
            line = f"• {ru_name}: {weight:g}кг x {reps}"
            if est_1rm:
                line += f" (1ПМ ≈ {est_1rm:g})"
            response += line + "\n"

    await callback.message.answer(response, parse_mode="HTML")
    await callback.answer()
