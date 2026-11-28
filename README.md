# 🏋️ Fitness Bot

Telegram-бот для учёта тренировок в тренажёрном зале с веб-приложением (Telegram WebApp) для ввода подходов и аналитики.

**Версия:** `v1` — стабильное ядро.

---

## ✨ Возможности

- **Профиль атлета** — возраст, вес, рост, пол, стаж (FSM-диалог).
- **Тренировочные сессии** — начать/назвать/завершить тренировку, история по датам.
- **Ввод подходов через WebApp** — выбор упражнения по категориям/поиску, степперы веса и повторений, таймер отдыха, квик-чипсы.
- **Аналитика** — расчёт разового максимума (**1ПМ по формуле Бжицки**) и баланс мышечных групп за 30 дней.
- **Доступ по белому списку** (`ALLOWED_USERS`).
- **Асинхронность** — aiogram 3.x + вынос блокирующих операций в `asyncio.to_thread`.
- **Надёжная БД** — SQLite в режиме WAL + `busy_timeout`.

---

## 🧱 Структура проекта

```
PythonTgv1/
├── app/                        # пакет с логикой бота
│   ├── __init__.py
│   ├── config.py               # BOT_TOKEN, ALLOWED_USERS, WEBAPP_URL, DB_PATH, is_allowed()
│   ├── constants.py            # EXERCISE_NAMES, EXERCISE_CATEGORIES
│   ├── states.py               # FSM-состояния (ProfileForm, SessionState)
│   ├── db.py                   # доступ к SQLite (get_db + репозиторий функций)
│   ├── analytics.py            # 1ПМ, баланс мышц, генерация WebApp-URL (с кэшем)
│   ├── keyboards.py            # сборка клавиатур
│   ├── main.py                 # точка сборки (Dispatcher) и запуск
│   └── handlers/               # роутеры
│       ├── common.py           # /start, /cancel, глобальный обработчик ошибок
│       ├── profile.py          # профиль
│       ├── sessions.py         # старт/название/завершение тренировки
│       ├── history.py          # история
│       └── webapp.py           # приём данных из WebApp
├── index.html                  # фронтенд WebApp (хостится отдельно, напр. shmu14kvpn.ru)
├── deploy/
│   └── fitnessbot.service      # systemd-юнит для автозапуска на сервере
├── bot.py                      # тонкий launcher (совместимость: `python bot.py`)
├── requirements.txt
├── AGENTS.md                   # правила разработки для ИИ-агентов
└── tests.py                    # лабораторные SQL-запросы (не часть бота)
```

> **Стек:** Python 3.12+ · aiogram 3.x · SQLite (`sqlite3`) · python-dotenv.

---

## 🚀 Запуск

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# .env в корне проекта: BOT_TOKEN=<токен>
python app/main.py                 # либо: python -m app.main
```

### Переменные окружения (`.env`)

| Переменная | Обяз. | Описание |
|---|---|---|
| `BOT_TOKEN` | да | Токен бота (берётся из `os.getenv`, в коде не хранится). |
| `DB_PATH`  | нет | Путь к БД. По умолчанию `fitness.db` в корне проекта. Относительный путь считается от корня (напр. `app/fitness.db`). |

### WebApp

- `index.html` **хостится отдельно** (веб-сервер), бот лишь отдаёт URL с зашитой в base64 аналитикой (`?stats=...`).
- При обновлении фронтенда **поднимай кэш-бастер** `?v=` в `app/config.py`, иначе Telegram отдаст старую версию.
- При добавлении упражнения обновляй **три места**: `EXERCISE_NAMES`, `EXERCISE_CATEGORIES` (в `app/constants.py`) **и** массив `EXERCISES` в `index.html` — `id` должны совпадать.

---

## 🗄 База данных

| Таблица | Назначение |
|---|---|
| `users`    | Профили атлетов (tg_id, параметры, стаж) |
| `sessions` | Тренировки (название, старт/финиш, `is_active`) |
| `workouts` | Подходы (упражнение, вес, повторения, дата) |

Время хранится в UTC+3 (`datetime('now', '+3 hours')`).

---

## 🌐 Деплой (systemd)

```bash
sudo cp deploy/fitnessbot.service /etc/systemd/system/fitnessbot.service
sudo systemctl daemon-reload
sudo systemctl enable --now fitnessbot
journalctl -u fitnessbot -f
```

В `deploy/fitnessbot.service` укажи свой `User`, `WorkingDirectory` и путь к `.venv/bin/python`.

---

## 🗺 Roadmap

- [x] **v1** — ядро: профиль, сессии, WebApp-ввод подходов, аналитика (1ПМ, баланс мышц), деплой через systemd.
- [ ] **v2 (планируется)** — ML-надстройка: обучение моделей на накопленных датасетах подходов для **предикта показателей**:
  - прогноз рабочего веса / прогресса по упражнению;
  - оценка восстановления и риска перетренированности;
  - рекомендации по объёму и балансу мышечных групп.
- [ ] Экспорт/графики динамики, периодизация, напоминания.

---

## 📌 Заметки

- Все обработчики проверяют белый список (`ALLOWED_USERS`).
- Не логируй и не коммить `BOT_TOKEN`; `.env` не должен попадать в git.
- Блокирующие вызовы SQLite выполняются через `asyncio.to_thread`, чтобы не «залипал» event loop.