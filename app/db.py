"""Слой доступа к базе данных SQLite.

Все функции синхронные. Их следует вызывать из обработчиков через
``asyncio.to_thread(...)``, чтобы не блокировать event loop (именно блокировка
event loop синхронными запросами к SQLite приводила к «зависаниям» кнопок).
"""

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager

from app.config import DB_PATH
from app.constants import EXERCISES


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


def _column_exists(conn: sqlite3.Connection, table: str, column: str) -> bool:
    """Проверить наличие колонки в таблице (для безопасных миграций)."""
    cursor = conn.execute(f"PRAGMA table_info({table})")
    return any(row[1] == column for row in cursor.fetchall())


def _ensure_column(conn: sqlite3.Connection, table: str, column: str, ddl: str) -> None:
    """Добавить колонку, если её нет (ALTER TABLE без потери данных)."""
    if not _column_exists(conn, table, column):
        conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {ddl}")


def init_db() -> None:
    """Создать таблицы (если их ещё нет) и применить миграции схемы."""
    with get_db() as conn:
        cursor = conn.cursor()
        # Справочник упражнений (объект «Упражнение»)
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS exercises (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                muscle_group TEXT,
                equipment TEXT,
                difficulty_coeff REAL DEFAULT 1.0,
                is_bodyweight INTEGER DEFAULT 0
            )
        ''')
        # Таблица атлетов
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                tg_id INTEGER PRIMARY KEY,
                name TEXT,
                age INTEGER,
                weight REAL,
                height INTEGER,
                gender TEXT,
                experience_months INTEGER,
                level TEXT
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
                duration_min INTEGER,
                rpe INTEGER,
                is_active INTEGER DEFAULT 1,
                FOREIGN KEY (user_id) REFERENCES users (tg_id)
            )
        ''')
        # Таблица подходов
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS workouts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id INTEGER,
                exercise_id TEXT,
                weight REAL,
                added_weight REAL DEFAULT 0,
                is_bodyweight INTEGER DEFAULT 0,
                reps INTEGER,
                est_1rm REAL,
                date TIMESTAMP DEFAULT (datetime('now', '+3 hours')),
                FOREIGN KEY (session_id) REFERENCES sessions (id),
                FOREIGN KEY (exercise_id) REFERENCES exercises (id)
            )
        ''')
        # Аналитические отчёты (объект «Аналитический отчёт»)
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS reports (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                category TEXT,
                exercise_id TEXT,
                generated_at TIMESTAMP DEFAULT (datetime('now', '+3 hours')),
                period_days INTEGER,
                window_days INTEGER,
                n_windows INTEGER,
                trend_coeff REAL,
                r_squared REAL,
                metric TEXT,
                chart_path TEXT,
                FOREIGN KEY (user_id) REFERENCES users (tg_id),
                FOREIGN KEY (exercise_id) REFERENCES exercises (id)
            )
        ''')

        # --- Миграции для БД, созданных прежней версией приложения ---
        _ensure_column(conn, "users", "level", "TEXT")
        _ensure_column(conn, "sessions", "duration_min", "INTEGER")
        _ensure_column(conn, "sessions", "rpe", "INTEGER")
        if _column_exists(conn, "workouts", "exercise") and not _column_exists(
            conn, "workouts", "exercise_id"
        ):
            conn.execute("ALTER TABLE workouts RENAME COLUMN exercise TO exercise_id")
        _ensure_column(conn, "workouts", "exercise_id", "TEXT")
        _ensure_column(conn, "workouts", "added_weight", "REAL DEFAULT 0")
        _ensure_column(conn, "workouts", "is_bodyweight", "INTEGER DEFAULT 0")
        _ensure_column(conn, "workouts", "est_1rm", "REAL")
        _ensure_column(conn, "reports", "category", "TEXT")
        _ensure_column(conn, "reports", "window_days", "INTEGER")
        _ensure_column(conn, "reports", "n_windows", "INTEGER")
        _ensure_column(conn, "reports", "r_squared", "REAL")
        _ensure_column(conn, "reports", "metric", "TEXT")

    seed_exercises()


def seed_exercises() -> None:
    """Синхронизировать справочник упражнений в БД с EXERCISES из constants.py.

    Выполняется при каждом запуске (upsert), поэтому добавление упражнения в
    constants.py автоматически попадает в таблицу exercises.
    """
    with get_db() as conn:
        conn.executemany(
            '''INSERT INTO exercises
                   (id, name, muscle_group, equipment, difficulty_coeff, is_bodyweight)
               VALUES (:id, :name, :muscle_group, :equipment, :difficulty_coeff, :is_bodyweight)
               ON CONFLICT(id) DO UPDATE SET
                   name = excluded.name,
                   muscle_group = excluded.muscle_group,
                   equipment = excluded.equipment,
                   difficulty_coeff = excluded.difficulty_coeff,
                   is_bodyweight = excluded.is_bodyweight''',
            EXERCISES,
        )


# --- Пользователи ---

def ensure_user(tg_id: int, name: str) -> None:
    with get_db() as conn:
        conn.execute(
            'INSERT OR IGNORE INTO users (tg_id, name) VALUES (?, ?)',
            (tg_id, name),
        )


def get_user_profile(tg_id: int):
    """Вернуть (age, weight, height, gender, experience_months, level)."""
    with get_db() as conn:
        cursor = conn.execute(
            '''SELECT age, weight, height, gender, experience_months, level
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
    level: str | None = None,
) -> None:
    """Создать/обновить профиль. level=None сохраняет прежнее значение."""
    with get_db() as conn:
        conn.execute(
            'INSERT OR IGNORE INTO users (tg_id, name) VALUES (?, ?)',
            (tg_id, name),
        )
        conn.execute(
            '''UPDATE users
               SET age = ?, weight = ?, height = ?, gender = ?,
                   experience_months = ?, level = COALESCE(?, level)
               WHERE tg_id = ?''',
            (age, weight, height, gender, experience_months, level, tg_id),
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


def finish_active_session(tg_id: int, rpe: int | None = None) -> None:
    """Завершить активную сессию: зафиксировать время, длительность и RPE.

    Длительность (duration_min) считается как разница между временем старта и
    текущим моментом в минутах. rpe — субъективная оценка утомляемости (1..10);
    если None, прежнее значение сохраняется.
    """
    with get_db() as conn:
        conn.execute(
            '''UPDATE sessions
               SET is_active = 0,
                   end_time = (datetime('now', '+3 hours')),
                   duration_min = CAST(
                       (julianday(datetime('now', '+3 hours')) - julianday(start_time)) * 1440
                       AS INTEGER),
                   rpe = COALESCE(?, rpe)
               WHERE user_id = ? AND is_active = 1''',
            (rpe, tg_id),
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

def insert_workout(
    session_id: int,
    exercise_id: str,
    weight: float,
    reps: int,
    added_weight: float = 0.0,
    is_bodyweight: int = 0,
    est_1rm: float = 0.0,
) -> None:
    """Сохранить подход.

    weight — эффективная нагрузка (для упражнений с собственным весом это
    вес тела + отягощение), added_weight — добавленное отягощение,
    est_1rm — расчётный разовый максимум (целевая ML-метрика).
    """
    with get_db() as conn:
        conn.execute(
            '''INSERT INTO workouts
                   (session_id, exercise_id, weight, added_weight, is_bodyweight, reps, est_1rm)
               VALUES (?, ?, ?, ?, ?, ?, ?)''',
            (session_id, exercise_id, weight, added_weight, is_bodyweight, reps, est_1rm),
        )


def get_session_workouts(session_id: int):
    """Подходы сессии: (id, exercise_id, weight, reps, est_1rm)."""
    with get_db() as conn:
        cursor = conn.execute(
            '''SELECT id, exercise_id, weight, reps, est_1rm FROM workouts
               WHERE session_id = ? ORDER BY date ASC''',
            (session_id,),
        )
        return cursor.fetchall()


def delete_workout(workout_id: int, tg_id: int):
    """Удалить подход, если он принадлежит пользователю.

    Возвращает id сессии, из которой удалён подход, либо None (если не найден
    или принадлежит другому пользователю).
    """
    with get_db() as conn:
        row = conn.execute(
            '''SELECT workouts.session_id FROM workouts
               JOIN sessions ON workouts.session_id = sessions.id
               WHERE workouts.id = ? AND sessions.user_id = ?''',
            (workout_id, tg_id),
        ).fetchone()
        if not row:
            return None
        conn.execute("DELETE FROM workouts WHERE id = ?", (workout_id,))
        return row[0]


def delete_session(session_id: int, tg_id: int) -> bool:
    """Удалить тренировку и все её подходы (если сессия принадлежит пользователю)."""
    with get_db() as conn:
        row = conn.execute(
            "SELECT id FROM sessions WHERE id = ? AND user_id = ?",
            (session_id, tg_id),
        ).fetchone()
        if not row:
            return False
        conn.execute("DELETE FROM workouts WHERE session_id = ?", (session_id,))
        conn.execute("DELETE FROM sessions WHERE id = ?", (session_id,))
        return True


def get_user_workout_rows(tg_id: int):
    """Все подходы пользователя для аналитики (exercise_id, weight, reps, is_recent)."""
    with get_db() as conn:
        cursor = conn.execute(
            '''SELECT workouts.exercise_id, workouts.weight, workouts.reps,
                      CASE WHEN workouts.date >= datetime('now', '+3 hours', '-30 days')
                           THEN 1 ELSE 0 END AS is_recent
               FROM workouts
               JOIN sessions ON workouts.session_id = sessions.id
               WHERE sessions.user_id = ?''',
            (tg_id,),
        )
        return cursor.fetchall()


# --- Справочник упражнений ---

def get_exercises():
    """Все упражнения справочника: (id, name, muscle_group, equipment,
    difficulty_coeff, is_bodyweight)."""
    with get_db() as conn:
        cursor = conn.execute(
            '''SELECT id, name, muscle_group, equipment, difficulty_coeff, is_bodyweight
               FROM exercises ORDER BY muscle_group, name''',
        )
        return cursor.fetchall()


# --- Агрегация данных для обучения (Функция 3) ---

def get_exercise_samples(tg_id: int, exercise_id: str, period_days: int):
    """Выборка подходов атлета по упражнению за период (для ML/анализа).

    Возвращает список кортежей (date, weight, reps, est_1rm, is_bodyweight,
    added_weight), отсортированный по времени.
    """
    with get_db() as conn:
        cursor = conn.execute(
            '''SELECT workouts.date, workouts.weight, workouts.reps, workouts.est_1rm,
                      workouts.is_bodyweight, workouts.added_weight
               FROM workouts
               JOIN sessions ON workouts.session_id = sessions.id
               WHERE sessions.user_id = ?
                 AND workouts.exercise_id = ?
                 AND workouts.date >= datetime('now', '+3 hours', ?)
               ORDER BY workouts.date ASC''',
            (tg_id, exercise_id, f"-{int(period_days)} days"),
        )
        return cursor.fetchall()


def get_category_samples(tg_id: int, muscle_group: str, period_days: int):
    """Выборка подходов атлета по мышечной группе за период (для тренда по категории).

    Возвращает (date, est_1rm, difficulty_coeff, weight, reps), отсортировано по времени.
    """
    with get_db() as conn:
        cursor = conn.execute(
            '''SELECT workouts.date, workouts.est_1rm, exercises.difficulty_coeff,
                      workouts.weight, workouts.reps
               FROM workouts
               JOIN sessions ON workouts.session_id = sessions.id
               JOIN exercises ON workouts.exercise_id = exercises.id
               WHERE sessions.user_id = ?
                 AND exercises.muscle_group = ?
                 AND workouts.date >= datetime('now', '+3 hours', ?)
               ORDER BY workouts.date ASC''',
            (tg_id, muscle_group, f"-{int(period_days)} days"),
        )
        return cursor.fetchall()


# --- Аналитические отчёты ---

def insert_report(
    user_id: int,
    category: str,
    period_days: int,
    window_days: int,
    n_windows: int,
    trend_coeff: float,
    r_squared: float,
    metric: str,
    chart_path: str,
) -> int:
    """Сохранить метаданные сгенерированного отчёта и вернуть его id."""
    with get_db() as conn:
        cursor = conn.execute(
            '''INSERT INTO reports
                   (user_id, category, period_days, window_days, n_windows,
                    trend_coeff, r_squared, metric, chart_path)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)''',
            (user_id, category, period_days, window_days, n_windows,
             trend_coeff, r_squared, metric, chart_path),
        )
        return cursor.lastrowid


def get_user_reports(tg_id: int):
    """Отчёты пользователя: (id, category, generated_at, period_days,
    trend_coeff, r_squared, chart_path)."""
    with get_db() as conn:
        cursor = conn.execute(
            '''SELECT id, category, generated_at, period_days, trend_coeff, r_squared, chart_path
               FROM reports WHERE user_id = ? ORDER BY generated_at DESC''',
            (tg_id,),
        )
        return cursor.fetchall()
