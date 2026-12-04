"""Обработчики аналитических отчётов о тренде силовых показателей (Функция 4).

Поток: «📈 Прогресс» -> выбор категории -> выбор периода -> расчёт и отправка графика.
"""

import asyncio

from aiogram import F, Router, types
from aiogram.fsm.context import FSMContext
from aiogram.types import FSInputFile

from app.config import is_allowed
from app.constants import SLUG_TO_CATEGORY
from app.keyboards import progress_category_keyboard, progress_period_keyboard
from app.reports import MIN_WINDOWS, WINDOW_DAYS, generate_report

router = Router(name="reports")


@router.message(F.text == "📈 Прогресс")
async def progress_start(message: types.Message, state: FSMContext) -> None:
    await state.clear()
    if not is_allowed(message.from_user.id):
        return
    await message.answer(
        "Выбери группу мышц для анализа тренда силовых показателей:",
        reply_markup=progress_category_keyboard(),
    )


@router.callback_query(F.data.startswith("rep:cat:"))
async def progress_choose_period(callback: types.CallbackQuery) -> None:
    if not is_allowed(callback.from_user.id):
        await callback.answer()
        return

    slug = callback.data.split(":")[2]
    category = SLUG_TO_CATEGORY.get(slug)
    if not category:
        await callback.answer("Неизвестная категория", show_alert=True)
        return

    await callback.message.edit_text(
        f"<b>{category}</b>: выбери период анализа тренда:",
        reply_markup=progress_period_keyboard(slug),
        parse_mode="HTML",
    )
    await callback.answer()


@router.callback_query(F.data.startswith("rep:per:"))
async def progress_generate(callback: types.CallbackQuery) -> None:
    if not is_allowed(callback.from_user.id):
        await callback.answer()
        return

    _, _, slug, days_str = callback.data.split(":")
    category = SLUG_TO_CATEGORY.get(slug)
    if not category:
        await callback.answer("Неизвестная категория", show_alert=True)
        return
    period_days = int(days_str)

    await callback.answer("Считаю тренд…")
    await callback.message.edit_text(
        f"⏳ Генерирую отчёт: <b>{category}</b>, {period_days} дн.…",
        parse_mode="HTML",
    )

    result = await asyncio.to_thread(
        generate_report, callback.from_user.id, category, period_days
    )

    if result is None:
        await callback.message.answer(
            f"Недостаточно данных по категории «{category}» за выбранный период.\n"
            f"Для оценки тренда нужно минимум {MIN_WINDOWS} окон по {WINDOW_DAYS} дней "
            f"(~{MIN_WINDOWS * WINDOW_DAYS // 7} недель истории)."
        )
        return

    trend = result["trend"]
    if trend["slope"] > 0:
        direction = "📈 прогресс"
    elif trend["slope"] < 0:
        direction = "📉 регресс"
    else:
        direction = "➖ стагнация"

    caption = (
        f"<b>{category}</b>: {direction}\n"
        f"Коэффициент тренда: <b>{trend['slope']:.3f}</b> / окно ({WINDOW_DAYS} дн.)\n"
        f"R²: {trend['r2']:.2f}\n"
        f"Окон в выборке: {trend['n_windows']}"
    )
    await callback.message.answer_photo(
        FSInputFile(result["chart_path"]),
        caption=caption,
        parse_mode="HTML",
    )
