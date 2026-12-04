-- ============================================================================
-- Fitness Bot — схема базы данных (эталон для отчёта по курсовой работе)
-- СУБД: SQLite (в проекте). Ниже приведён DDL и соответствие объектам из ТЗ.
-- Примечание: для MySQL см. блок «Соответствие MySQL» в конце файла.
-- ============================================================================

-- Объект 1: «Пользователь» (Атлет)
-- Идентификатор: tg_id. level — категориальный признак для ML.
CREATE TABLE IF NOT EXISTS users (
    tg_id             INTEGER PRIMARY KEY,   -- Telegram ID (идентифицирующее свойство)
    name              TEXT,                  -- имя
    age               INTEGER,               -- возраст
    weight            REAL,                  -- вес, кг (нужен для упражнений с собственным весом)
    height            INTEGER,               -- рост, см
    gender            TEXT,                  -- пол
    experience_months INTEGER,               -- тренировочный стаж, мес.
    level             TEXT                   -- уровень подготовки (novice/intermediate/advanced)
);

-- Объект 4: «Упражнение» (Справочник)
-- Идентификатор: id (код упражнения). Сидируется из app/constants.py (EXERCISES).
CREATE TABLE IF NOT EXISTS exercises (
    id               TEXT PRIMARY KEY,       -- код упражнения
    name             TEXT NOT NULL,          -- наименование
    muscle_group     TEXT,                   -- целевая мышечная группа
    equipment        TEXT,                   -- тип спортивного инвентаря
    difficulty_coeff REAL DEFAULT 1.0,       -- весовой коэффициент сложности (нормализация ML)
    is_bodyweight    INTEGER DEFAULT 0       -- признак упражнения «с собственным весом»
);

-- Объект 2: «Тренировочная сессия»
-- Идентификатор: id. Связь с users (1:N).
CREATE TABLE IF NOT EXISTS sessions (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id      INTEGER NOT NULL,           -- FK -> users.tg_id
    name         TEXT,                       -- название тренировки
    start_time   TIMESTAMP DEFAULT (datetime('now', '+3 hours')),  -- начало (UTC+3)
    end_time     TIMESTAMP,                  -- окончание
    duration_min INTEGER,                    -- продолжительность, мин
    rpe          INTEGER,                    -- субъективная утомляемость (1..10)
    is_active    INTEGER DEFAULT 1,          -- признак активной сессии
    FOREIGN KEY (user_id) REFERENCES users (tg_id)
);

-- Объект 3: «Подход» (Выполненное упражнение)
-- Идентификатор: id. Связи: sessions (1:N) и exercises (1:N).
CREATE TABLE IF NOT EXISTS workouts (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id    INTEGER NOT NULL,          -- FK -> sessions.id
    exercise_id   TEXT NOT NULL,             -- FK -> exercises.id
    weight        REAL,                      -- эффективная нагрузка (для СВ = вес тела + отягощение)
    added_weight  REAL DEFAULT 0,            -- добавленное отягощение
    is_bodyweight INTEGER DEFAULT 0,         -- выполнялось ли с собственным весом
    reps          INTEGER,                   -- фактическое количество повторений
    est_1rm       REAL,                      -- расчётный разовый максимум (целевая ML-метрика)
    date          TIMESTAMP DEFAULT (datetime('now', '+3 hours')),  -- время фиксации
    FOREIGN KEY (session_id)  REFERENCES sessions (id),
    FOREIGN KEY (exercise_id) REFERENCES exercises (id)
);

-- Объект 5: «Аналитический отчёт» (Визуализация)
-- Идентификатор: id. Связи: users (1:N), exercises (1:N).
-- Логика генерации графиков/регрессии — этап B (пока не реализована).
CREATE TABLE IF NOT EXISTS reports (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id      INTEGER NOT NULL,           -- FK -> users.tg_id
    category     TEXT,                       -- анализируемая мышечная группа
    exercise_id  TEXT,                       -- FK -> exercises.id (если отчёт по упражнению)
    generated_at TIMESTAMP DEFAULT (datetime('now', '+3 hours')),  -- дата генерации
    period_days  INTEGER,                    -- анализируемый период, дней
    window_days  INTEGER,                    -- длина окна агрегации, дней (14)
    n_windows    INTEGER,                    -- число окон (точек) в выборке
    trend_coeff  REAL,                       -- коэффициент регрессионного тренда (slope)
    r_squared    REAL,                       -- коэффициент детерминации R^2
    metric       TEXT,                       -- анализируемая метрика (1rm)
    chart_path   TEXT,                       -- системный путь к файлу графика
    FOREIGN KEY (user_id)     REFERENCES users (tg_id),
    FOREIGN KEY (exercise_id) REFERENCES exercises (id)
);

-- ============================================================================
-- Связи (relationship):
--   users     1 : N  sessions   (users.tg_id   -> sessions.user_id)
--   sessions  1 : N  workouts   (sessions.id   -> workouts.session_id)
--   exercises 1 : N  workouts   (exercises.id  -> workouts.exercise_id)
--   users     1 : N  reports    (users.tg_id   -> reports.user_id)
--   exercises 1 : N  reports    (exercises.id  -> reports.exercise_id)
--
-- Нормализация: схема приведена к 3НФ — справочник упражнений вынесен
-- в отдельную таблицу (устранены транзитивные зависимости от описания упражнения).
-- ============================================================================

-- ============================================================================
-- Соответствие MySQL (если требуется портировать проект на MySQL):
--   INTEGER PRIMARY KEY AUTOINCREMENT  ->  INT AUTO_INCREMENT PRIMARY KEY
--   TEXT                                ->  VARCHAR(255)
--   REAL                                ->  DECIMAL(6,2) / FLOAT
--   INTEGER                             ->  TINYINT / INT
--   TIMESTAMP DEFAULT (datetime('now','+3 hours'))  ->  DATETIME DEFAULT CURRENT_TIMESTAMP
--        (UTC+3 задаётся через SET time_zone = '+03:00' на уровне соединения)
--   INSERT ... ON CONFLICT(id) DO UPDATE SET ...  ->  INSERT ... ON DUPLICATE KEY UPDATE ...
--   PRAGMA journal_mode=WAL / busy_timeout        ->  InnoDB (движок по умолчанию)
-- ============================================================================
