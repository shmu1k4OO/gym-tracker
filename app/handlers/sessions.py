"""Обработчики тренировочных сессий (start / name / finish)."""

import asyncio
from datetime import datetime

from aiogram import F, Router, types
from aiogram.fsm.context import FSMContext

from app.analytics import build_webapp_url
from app.config import is_allowed
from app.db import create_session, finish_active_session
from app.keyboards import (
    active_session_keyboard,
    main_menu_keyboard,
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
async def finish_session_handler(message: types.Message) -> None:
    if not is_allowed(message.from_user.id):
        return

    await asyncio.to_thread(finish_active_session, message.from_user.id)
    await message.answer("Тренировка завершена.", reply_markup=main_menu_keyboard())
