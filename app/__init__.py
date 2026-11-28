"""Пакет Telegram-бота «Fitness Bot».

Модульная структура:
- config     — конфигурация и переменные окружения
- constants  — справочники упражнений
- states     — FSM-состояния
- db         — доступ к SQLite (синхронные функции для asyncio.to_thread)
- analytics  — расчёты 1ПМ, баланса мышц и генерация WebApp-URL
- keyboards  — сборка клавиатур
- handlers   — роутеры с обработчиками апдейтов
"""
