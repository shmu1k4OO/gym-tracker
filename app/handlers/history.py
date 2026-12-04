"""Обработчики истории тренировок: просмотр и удаление подходов/тренировок."""

import asyncio

from aiogram import F, Router, types
from aiogram.fsm.context import FSMContext
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from app.analytics import invalidate_analytics
from app.config import is_allowed
from app.constants import EXERCISE_NAMES
from app.db import (
    delete_session,
    delete_workout,
    get_session_info,
    get_session_workouts,
    get_user_sessions,
)

router = Router(name="history")


def _history_keyboard(sessions) -> InlineKeyboardMarkup:
    """Список тренировок: [открыть] + [🗑 удалить]."""
    rows = [
        [
            InlineKeyboardButton(
                text=f"🏋️ {name} ({start_time[:10]})",
                callback_data=f"show_session_{s_id}",
            ),
            InlineKeyboardButton(text="🗑", callback_data=f"del_session_{s_id}"),
        ]
        for s_id, name, start_time in sessions
    ]
    return InlineKeyboardMarkup(inline_keyboard=rows)


def _session_details_view(session_id: int, name: str, date_str: str, workouts):
    """Текст и клавиатура карточки тренировки с кнопками удаления подходов."""
    if not workouts:
        text = f"📋 <b>Тренировка: {name}</b>\n📅 {date_str}\n\n<i>Подходов не найдено.</i>"
        kb = InlineKeyboardMarkup(
            inline_keyboard=[
                [InlineKeyboardButton(text="🗑 Удалить тренировку", callback_data=f"del_session_{session_id}")],
            ]
        )
        return text, kb

    lines = [f"📋 <b>Тренировка: {name}</b>", f"📅 {date_str}", "", "<b>Подходы:</b>"]
    rows = []
    for idx, (w_id, exercise_id, weight, reps, est_1rm) in enumerate(workouts, start=1):
        ru_name = EXERCISE_NAMES.get(exercise_id, exercise_id)
        line = f"{idx}. {ru_name}: {weight:g}кг × {reps}"
        if est_1rm:
            line += f" (1ПМ ≈ {est_1rm:g})"
        lines.append(line)
        rows.append(
            [InlineKeyboardButton(text=f"🗑 Удалить #{idx}", callback_data=f"del_workout_{w_id}")]
        )
    rows.append(
        [InlineKeyboardButton(text="🗑 Удалить тренировку", callback_data=f"del_session_{session_id}")]
    )
    return "\n".join(lines), InlineKeyboardMarkup(inline_keyboard=rows)


async def _render_history(message, tg_id: int) -> None:
    sessions = await asyncio.to_thread(get_user_sessions, tg_id)
    if not sessions:
        await message.answer("Твоя история записей пуста!")
        return
    await message.answer(
        "📚 <b>Твои последние тренировки:</b>\n"
        "Открой для деталей или нажми 🗑 для удаления.",
        reply_markup=_history_keyboard(sessions),
        parse_mode="HTML",
    )


async def _show_details(message, session_id: int, tg_id: int, edit: bool = False) -> None:
    session_info = await asyncio.to_thread(get_session_info, session_id)
    if not session_info:
        await message.answer("Ошибка: тренировка не найдена.")
        return
    workouts = await asyncio.to_thread(get_session_workouts, session_id)
    name, start_time = session_info
    text, kb = _session_details_view(session_id, name, start_time[:10], workouts)
    if edit:
        await message.edit_text(text, reply_markup=kb, parse_mode="HTML")
    else:
        await message.answer(text, reply_markup=kb, parse_mode="HTML")


@router.message(F.text == "📊 Моя история")
async def history_handler(message: types.Message, state: FSMContext) -> None:
    await state.clear()
    if not is_allowed(message.from_user.id):
        return
    await _render_history(message, message.from_user.id)


@router.callback_query(F.data.startswith("show_session_"))
async def show_session_details(callback: types.CallbackQuery) -> None:
    if not is_allowed(callback.from_user.id):
        await callback.answer()
        return
    session_id = int(callback.data.split("_")[2])
    await _show_details(callback.message, session_id, callback.from_user.id)
    await callback.answer()


@router.callback_query(F.data.startswith("del_workout_"))
async def delete_workout_handler(callback: types.CallbackQuery) -> None:
    if not is_allowed(callback.from_user.id):
        await callback.answer()
        return
    workout_id = int(callback.data.split("_")[2])
    session_id = await asyncio.to_thread(delete_workout, workout_id, callback.from_user.id)
    if session_id is None:
        await callback.answer("Подход не найден", show_alert=True)
        return
    invalidate_analytics(callback.from_user.id)
    await _show_details(callback.message, session_id, callback.from_user.id, edit=True)
    await callback.answer("Подход удалён")


# ВАЖНО: обработчик подтверждения должен идти РАНЬШЕ общего del_session_,
# иначе общий перехватит callback с префиксом del_session_confirm_.
@router.callback_query(F.data.startswith("del_session_confirm_"))
async def delete_session_confirm(callback: types.CallbackQuery) -> None:
    if not is_allowed(callback.from_user.id):
        await callback.answer()
        return
    session_id = int(callback.data.split("_")[3])
    ok = await asyncio.to_thread(delete_session, session_id, callback.from_user.id)
    invalidate_analytics(callback.from_user.id)
    if not ok:
        await callback.answer("Тренировка не найдена", show_alert=True)
        return
    await callback.message.edit_text("🗑 Тренировка удалена.")
    await callback.answer("Удалено")


@router.callback_query(F.data.startswith("del_session_"))
async def delete_session_request(callback: types.CallbackQuery) -> None:
    if not is_allowed(callback.from_user.id):
        await callback.answer()
        return
    session_id = int(callback.data.split("_")[2])
    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="✅ Да, удалить", callback_data=f"del_session_confirm_{session_id}")],
        ]
    )
    await callback.message.edit_text(
        "Удалить эту тренировку вместе со всеми подходами? Действие необратимо.",
        reply_markup=kb,
    )
    await callback.answer()
