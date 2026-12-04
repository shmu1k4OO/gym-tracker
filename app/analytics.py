"""Аналитика: расчёт 1ПМ по Бжицки, баланс мышц и генерация WebApp-URL."""

import base64
import json
import time
import urllib.parse

from app.config import WEBAPP_URL
from app.constants import EXERCISE_CATEGORIES
from app.db import get_user_profile, get_user_workout_rows

# Небольшой кэш, чтобы не гонять тяжёлый JOIN на каждое сохранение подхода.
CACHE_TTL_SECONDS = 30.0
_analytics_cache: dict[int, tuple[float, dict]] = {}


def calc_brzycki_1rm(weight: float, reps: int) -> float:
    """Расчёт разового максимума по формуле Бжицки (для 1..12 повторов)."""
    if weight <= 0 or reps <= 0 or reps > 12:
        return 0.0
    result = weight * 36 / (37 - reps)
    return round(result, 1)


def get_user_analytics(user_id: int) -> dict:
    best_1rm: dict = {}
    counts = {"Грудь": 0, "Спина": 0, "Ноги": 0, "Руки": 0}

    for exercise, weight, reps, is_recent in get_user_workout_rows(user_id):
        res = calc_brzycki_1rm(weight=weight, reps=reps)
        if res > 0:
            best_1rm[exercise] = max(best_1rm.get(exercise, 0.0), res)

        category = EXERCISE_CATEGORIES.get(exercise)
        if is_recent == 1 and category in counts:
            counts[category] += 1

    total_sets = sum(counts.values())
    muscle_balance = {}
    for cat, count in counts.items():
        pct = round((count / total_sets) * 100, 1) if total_sets > 0 else 0.0
        muscle_balance[cat] = {"sets": count, "pct": pct}

    return {
        "best_1rm": best_1rm,
        "muscle_balance": muscle_balance,
        "total_sets": total_sets,
    }


def get_user_analytics_cached(user_id: int) -> dict:
    """Аналитика с коротким TTL-кэшем."""
    now = time.monotonic()
    cached = _analytics_cache.get(user_id)
    if cached and now - cached[0] < CACHE_TTL_SECONDS:
        return cached[1]

    data = get_user_analytics(user_id)
    _analytics_cache[user_id] = (now, data)
    return data


def invalidate_analytics(user_id: int) -> None:
    """Сбросить кэш аналитики (вызывать после добавления подхода)."""
    _analytics_cache.pop(user_id, None)


def build_webapp_url(user_id: int) -> str:
    """Собрать URL веб-приложения с зашитой в base64 аналитикой пользователя.

    Помимо аналитики передаём вес тела атлета (bodyweight) — он нужен фронтенду,
    чтобы считать эффективную нагрузку для упражнений с собственным весом.
    """
    analytics = get_user_analytics_cached(user_id)
    profile = get_user_profile(user_id)
    bodyweight = profile[1] if profile and profile[1] else 0

    payload = {
        "best_1rm": analytics["best_1rm"],
        "muscle_balance": analytics["muscle_balance"],
        "total_sets": analytics["total_sets"],
        "bodyweight": bodyweight,
    }
    json_str = json.dumps(payload, ensure_ascii=False, separators=(',', ':'))
    b64_str = base64.urlsafe_b64encode(json_str.encode('utf-8')).decode('utf-8')
    sep = '&' if '?' in WEBAPP_URL else '?'
    return f"{WEBAPP_URL}{sep}stats={urllib.parse.quote(b64_str)}"
