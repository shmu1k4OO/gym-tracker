"""Слой доступа к базе данных SQLite.

Все функции синхронные. Их следует вызывать из обработчиков через
``asyncio.to_thread(...)``, чтобы не блокировать event loop (именно блокировка
event loop синхронными запросами к SQLite приводила к «зависаниям» кнопок).
"""

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager

from app.config import DB_PATH


@contextmanager
def get_db() -> Iterator[sqlite3.Connection]:
    """Открыть соединение с БД с нужными PRAGMA и гарантированным закрытием.

    Контекстный менеджер ``sqlite3.connect`` только коммитит/откатывает
    транзакцию, но НЕ закрывает соединение, поэтому закрываем его вручную.
    WAL + busy_timeout позволяют параллельным чтениям/записям не падать
    с ошибкой «database is locked».
    """
    conn = sqlite3.connect(DB_PATH, timeout=10)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA busy_timeout=10000")
    conn.execute("PRAGMA foreign_keys=ON")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db() -> None:
    """Создать таблицы, если их ещё нет."""
    with get_db() as conn:
        cursor = conn.cursor()
        # Таблица атлетов
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                tg_id INTEGER PRIMARY KEY,
                name TEXT,
                age INTEGER,
                weight REAL,
                height INTEGER,
                gender TEXT,
                experience_months INTEGER
            )
        ''')
        # Таблица сессий (тренировок)
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                name TEXT,
                start_time TIMESTAMP DEFAULT (datetime('now', '+3 hours')),
                end_time TIMESTAMP,
                is_active INTEGER DEFAULT 1,
                FOREIGN KEY (user_id) REFERENCES users (tg_id)
            )
        ''')
        # Таблица подходов
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS workouts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id INTEGER,
                exercise TEXT,
                weight REAL,
                reps INTEGER,
                date TIMESTAMP DEFAULT (datetime('now', '+3 hours')),
                FOREIGN KEY (session_id) REFERENCES sessions (id)
            )
        ''')


# --- Пользователи ---

def ensure_user(tg_id: int, name: str) -> None:
    with get_db() as conn:
        conn.execute(
            'INSERT OR IGNORE INTO users (tg_id, name) VALUES (?, ?)',
            (tg_id, name),
        )


def get_user_profile(tg_id: int):
    with get_db() as conn:
        cursor = conn.execute(
            '''SELECT age, weight, height, gender, experience_months
               FROM users WHERE tg_id = ?''',
            (tg_id,),
        )
        return cursor.fetchone()


def upsert_profile(
    tg_id: int,
    name: str,
    age: int,
    weight: float,
    height: int,
    gender: str,
    experience_months: int,
) -> None:
    with get_db() as conn:
        conn.execute(
            'INSERT OR IGNORE INTO users (tg_id, name) VALUES (?, ?)',
            (tg_id, name),
        )
        conn.execute(
            '''UPDATE users
               SET age = ?, weight = ?, height = ?, gender = ?, experience_months = ?
               WHERE tg_id = ?''',
            (age, weight, height, gender, experience_months, tg_id),
        )


# --- Сессии (тренировки) ---

def get_active_session_id(tg_id: int):
    with get_db() as conn:
        cursor = conn.execute(
            'SELECT id FROM sessions WHERE user_id = ? AND is_active = 1',
            (tg_id,),
        )
        row = cursor.fetchone()
        return row[0] if row else None


def create_session(tg_id: int, name: str):
    """Закрыть прошлые активные сессии пользователя и создать новую."""
    with get_db() as conn:
        conn.execute(
            'UPDATE sessions SET is_active = 0 WHERE user_id = ? AND is_active = 1',
            (tg_id,),
        )
        cursor = conn.execute(
            'INSERT INTO sessions (user_id, name) VALUES (?, ?)',
            (tg_id, name),
        )
        return cursor.lastrowid


def finish_active_session(tg_id: int) -> None:
    with get_db() as conn:
        conn.execute(
            '''UPDATE sessions
               SET is_active = 0, end_time = (datetime('now', '+3 hours'))
               WHERE user_id = ? AND is_active = 1''',
            (tg_id,),
        )


def get_user_sessions(tg_id: int):
    with get_db() as conn:
        cursor = conn.execute(
            '''SELECT id, name, start_time FROM sessions
               WHERE user_id = ? ORDER BY start_time DESC''',
            (tg_id,),
        )
        return cursor.fetchall()


def get_session_info(session_id: int):
    with get_db() as conn:
        cursor = conn.execute(
            'SELECT name, start_time FROM sessions WHERE id = ?',
            (session_id,),
        )
        return cursor.fetchone()


# --- Подходы ---

def insert_workout(session_id: int, exercise: str, weight: float, reps: int) -> None:
    with get_db() as conn:
        conn.execute(
            'INSERT INTO workouts (session_id, exercise, weight, reps) VALUES (?, ?, ?, ?)',
            (session_id, exercise, weight, reps),
        )


def get_session_workouts(session_id: int):
    with get_db() as conn:
        cursor = conn.execute(
            '''SELECT exercise, weight, reps FROM workouts
               WHERE session_id = ? ORDER BY date ASC''',
            (session_id,),
        )
        return cursor.fetchall()


def get_user_workout_rows(tg_id: int):
    """Все подходы пользователя для аналитики (exercise, weight, reps, is_recent)."""
    with get_db() as conn:
        cursor = conn.execute(
            '''SELECT workouts.exercise, workouts.weight, workouts.reps,
                      CASE WHEN workouts.date >= datetime('now', '+3 hours', '-30 days')
                           THEN 1 ELSE 0 END AS is_recent
               FROM workouts
               JOIN sessions ON workouts.session_id = sessions.id
               WHERE sessions.user_id = ?''',
            (tg_id,),
        )
        return cursor.fetchall()
