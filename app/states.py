"""FSM-состояния бота."""

from aiogram.fsm.state import State, StatesGroup


class ProfileForm(StatesGroup):
    waiting_for_age = State()
    waiting_for_weight = State()
    waiting_for_height = State()
    waiting_for_gender = State()
    waiting_for_experience = State()
    waiting_for_level = State()


class SessionState(StatesGroup):
    waiting_for_name = State()
    waiting_for_rpe = State()
