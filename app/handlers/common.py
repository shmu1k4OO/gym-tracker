"""Общие обработчики: запуск, отмена и глобальный обработчик ошибок."""

import asyncio
import logging

from aiogram import F, Router, types
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types.error_event import ErrorEvent

from app.analytics import build_webapp_url
from app.config import is_allowed
from app.db import ensure_user, get_active_session_id
from app.keyboards import active_session_keyboard, main_menu_keyboard

router = Router(name="common")


async def errors_handler(event: ErrorEvent) -> bool:
    """Глобальный обработчик необработанных исключений.

    Без него любая ошибка в хендлере приводила к тому, что пользователь
    не получал вообще никакого ответа (симптом «подход не сохранился
    и сообщения нет»). Теперь ошибка логируется и юзер видит уведомление.
    """
    logging.error(
        "Необработанная ошибка при обработке апдейта %s",
        event.update.update_id,
        exc_info=event.exception,
    )
    try:
        callback = event.update.callback_query
        if callback:
            await callback.answer("⚠️ Произошла ошибка, попробуй ещё раз.", show_alert=True)
            message = callback.message
        else:
            message = event.update.message
        if message:
            await message.answer("⚠️ Что-то пошло не так. Попробуй ещё раз.")
    except Exception as notify_error:  # noqa: BLE001
        logging.error("Не удалось уведомить пользователя об ошибке: %s", notify_error)
    return True


@router.message(Command("cancel"))
@router.message(F.text.lower() == "отмена")
async def cancel_handler(message: types.Message, state: FSMContext) -> None:
    if not is_allowed(message.from_user.id):
        return
    await state.clear()
    await message.answer("Действие отменено.")


@router.message(CommandStart())
async def start_handler(message: types.Message, state: FSMContext) -> None:
    await state.clear()
    user_id = message.from_user.id
    if not is_allowed(user_id):
        return

    await asyncio.to_thread(ensure_user, user_id, message.from_user.first_name)
    active_session_id = await asyncio.to_thread(get_active_session_id, user_id)

    if active_session_id:
        url = await asyncio.to_thread(build_webapp_url, user_id)
        await message.answer(
            "Тренировка продолжается:",
            reply_markup=active_session_keyboard(url),
        )
    else:
        await message.answer(
            f"Привет, {message.from_user.first_name}! Выбери действие:",
            reply_markup=main_menu_keyboard(),
        )
