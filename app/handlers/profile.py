"""Обработчики профиля пользователя."""

import asyncio

from aiogram import F, Router, types
from aiogram.fsm.context import FSMContext
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from app.config import is_allowed
from app.db import get_user_profile, upsert_profile
from app.states import ProfileForm

router = Router(name="profile")


@router.message(F.text == "👤 Мой профиль")
async def start_profile(message: types.Message, state: FSMContext) -> None:
    await state.clear()
    if not is_allowed(message.from_user.id):
        return

    user_data = await asyncio.to_thread(get_user_profile, message.from_user.id)

    if user_data and user_data[0] is not None:
        age, weight, height, gender, exp = user_data
        profile_text = (
            f"👤 <b>Твои параметры:</b>\n\n"
            f"Возраст: {age}\n"
            f"Вес: {weight} кг\n"
            f"Рост: {height} см\n"
            f"Пол: {gender}\n"
            f"Стаж: {exp} мес."
        )
        ikb = InlineKeyboardMarkup(
            inline_keyboard=[
                [InlineKeyboardButton(text="✏️ Изменить данные", callback_data="edit_profile")]
            ]
        )
        await message.answer(profile_text, parse_mode="HTML", reply_markup=ikb)
    else:
        await message.answer("Твой профиль еще не заполнен!\nСколько тебе полных лет? (Напиши число)")
        await state.set_state(ProfileForm.waiting_for_age)


@router.callback_query(F.data == "edit_profile")
async def edit_profile_callback(callback: types.CallbackQuery, state: FSMContext) -> None:
    if not is_allowed(callback.from_user.id):
        await callback.answer()
        return
    await callback.message.answer("Обновляем профиль!\nСколько тебе полных лет? (Напиши число)")
    await state.set_state(ProfileForm.waiting_for_age)
    await callback.answer()


@router.message(ProfileForm.waiting_for_age)
async def process_age(message: types.Message, state: FSMContext) -> None:
    if not is_allowed(message.from_user.id):
        return
    if not message.text or not message.text.isdigit():
        await message.answer("⚠️ Ошибка. Пожалуйста, введи возраст числом (например, 25) или нажми /cancel")
        return

    await state.update_data(age=int(message.text))
    await message.answer("Укажи свой вес в кг (Например 80.5):")
    await state.set_state(ProfileForm.waiting_for_weight)


@router.message(ProfileForm.waiting_for_weight)
async def process_weight(message: types.Message, state: FSMContext) -> None:
    if not is_allowed(message.from_user.id):
        return
    try:
        weight = float((message.text or "").replace(',', '.'))
    except ValueError:
        await message.answer("⚠️ Пожалуйста, введи число (например, 80.5) или нажми /cancel")
        return

    await state.update_data(weight=weight)
    await message.answer("Укажи свой рост в см (Например 180 - целые числа):")
    await state.set_state(ProfileForm.waiting_for_height)


@router.message(ProfileForm.waiting_for_height)
async def process_height(message: types.Message, state: FSMContext) -> None:
    if not is_allowed(message.from_user.id):
        return
    if not message.text or not message.text.isdigit():
        await message.answer("⚠️ Ошибка. Пожалуйста, введи рост числом (например, 180) или нажми /cancel")
        return

    await state.update_data(height=int(message.text))
    await message.answer("Укажи свой пол (М - мужской, Ж - женский)")
    await state.set_state(ProfileForm.waiting_for_gender)


@router.message(ProfileForm.waiting_for_gender)
async def process_gender(message: types.Message, state: FSMContext) -> None:
    if not is_allowed(message.from_user.id):
        return
    if not message.text or not message.text.isalpha():
        await message.answer("⚠️ Ошибка. Пожалуйста, введи пол буквой (например, М) или нажми /cancel")
        return

    await state.update_data(gender=str(message.text))
    await message.answer("Укажи свой стаж тренировок в месяцах (Например 18):")
    await state.set_state(ProfileForm.waiting_for_experience)


@router.message(ProfileForm.waiting_for_experience)
async def process_experience(message: types.Message, state: FSMContext) -> None:
    if not is_allowed(message.from_user.id):
        return
    if not message.text or not message.text.isdigit():
        await message.answer("⚠️ Ошибка. Пожалуйста, введи стаж числом месяцев (например, 18) или нажми /cancel")
        return

    await state.update_data(experience_months=int(message.text))
    data = await state.get_data()

    await asyncio.to_thread(
        upsert_profile,
        message.from_user.id,
        message.from_user.first_name,
        data['age'],
        data['weight'],
        data['height'],
        data['gender'],
        data['experience_months'],
    )

    await state.clear()
    await message.answer("✅ Профиль успешно сохранён!")
