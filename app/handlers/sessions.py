"""Обработчики тренировочных сессий (start / name / finish)."""

import asyncio
from datetime import datetime

from aiogram import F, Router, types
from aiogram.fsm.context import FSMContext

from app.analytics import build_webapp_url
from app.config import is_allowed
from app.db import create_session, finish_active_session, get_active_session_id
from app.keyboards import (
    active_session_keyboard,
    main_menu_keyboard,
    rpe_keyboard,
    session_name_keyboard,
)
from app.states import SessionState

router = Router(name="sessions")


@router.message(F.text == "▶️ Начать тренировку")
async def start_session_handler(message: types.Message, state: FSMContext) -> None:
    if not is_allowed(message.from_user.id):
        return
    await state.clear()

    current_date = datetime.now().strftime("%Y-%m-%d")
    await message.answer(
        "Введи название тренировки или нажми на дату ниже:",
        reply_markup=session_name_keyboard(current_date),
    )
    await state.set_state(SessionState.waiting_for_name)


@router.message(SessionState.waiting_for_name)
async def process_session_name(message: types.Message, state: FSMContext) -> None:
    if not is_allowed(message.from_user.id):
        return

    session_name = (message.text or "").strip()
    if not session_name:
        await message.answer("⚠️ Название тренировки не может быть пустым. Введи название ещё раз.")
        return

    user_id = message.from_user.id
    # create_session закрывает прошлые активные сессии и создаёт новую (атомарно)
    await asyncio.to_thread(create_session, user_id, session_name)
    await state.clear()

    url = await asyncio.to_thread(build_webapp_url, user_id)
    await message.answer("Хорошей тренировки!", reply_markup=active_session_keyboard(url))


@router.message(F.text == "⏹ Завершить тренировку")
async def finish_session_handler(message: types.Message, state: FSMContext) -> None:
    if not is_allowed(message.from_user.id):
        return

    active_session_id = await asyncio.to_thread(get_active_session_id, message.from_user.id)
    if not active_session_id:
        await message.answer("Нет активной тренировки.", reply_markup=main_menu_keyboard())
        return

    await state.clear()
    await message.answer(
        "Оцени свою утомляемость после тренировки (1 — легко, 10 — максимум):",
        reply_markup=rpe_keyboard(),
    )
    await state.set_state(SessionState.waiting_for_rpe)


@router.callback_query(SessionState.waiting_for_rpe, F.data.startswith("rpe_"))
async def process_rpe(callback: types.CallbackQuery, state: FSMContext) -> None:
    if not is_allowed(callback.from_user.id):
        await callback.answer()
        return

    value = callback.data.replace("rpe_", "")
    rpe = None if value == "skip" else int(value)

    await asyncio.to_thread(finish_active_session, callback.from_user.id, rpe)
    await state.clear()

    text = "Тренировка завершена."
    if rpe is not None:
        text += f" Утомляемость: {rpe}/10."
    await callback.message.answer(text, reply_markup=main_menu_keyboard())
    await callback.answer()
