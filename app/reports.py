"""Генерация аналитических отчётов о тренде силовых показателей (Функция 4).

Логика:
1. Выборка подходов атлета по мышечной группе за период.
2. Агрегация в окна по ``WINDOW_DAYS`` (14 дней): в каждом окне берётся
   максимальный нормализованный 1ПМ (нормализация — деление на difficulty_coeff).
3. Робастная линейная регрессия (``HuberRegressor``) -> коэффициент тренда (slope) и R^2.
4. Визуализация (``matplotlib``) -> PNG; путь сохраняется в таблице ``reports``.
"""

import time
from datetime import datetime

import matplotlib

matplotlib.use("Agg")  # безголовый бэкенд (без окна/дисплея, для сервера)

import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from sklearn.linear_model import HuberRegressor  # noqa: E402

from app.analytics import calc_brzycki_1rm
from app.config import CHARTS_DIR
from app.constants import CATEGORY_SLUGS
from app.db import get_category_samples, insert_report

WINDOW_DAYS = 14   # длина окна агрегации, дней
MIN_WINDOWS = 5    # минимум окон для оценки тренда
METRIC = "1rm"     # анализируемая метрика


def aggregate_windows(samples):
    """Свернуть подходы в окна по ``WINDOW_DAYS``.

    samples: список (date, est_1rm, difficulty_coeff, weight, reps).
    Возвращает отсортированный список пар (номер_окна, нормализованный_1ПМ):
    в каждом окне остаётся максимум (лучший подход).
    """
    parsed = []
    for date_str, est_1rm, coeff, weight, reps in samples:
        # est_1rm может быть NULL в старых записях — считаем на лету.
        est = est_1rm if est_1rm else calc_brzycki_1rm(weight or 0, reps or 0)
        if not est or est <= 0:
            continue
        try:
            dt = datetime.fromisoformat(date_str)
        except (ValueError, TypeError):
            continue
        parsed.append((dt, est / (coeff or 1.0)))

    if not parsed:
        return []

    parsed.sort(key=lambda item: item[0])
    start = parsed[0][0]
    windows: dict[int, float] = {}
    for dt, value in parsed:
        idx = int((dt - start).days // WINDOW_DAYS)
        windows[idx] = max(windows.get(idx, 0.0), value)
    return sorted(windows.items())


def build_trend(samples):
    """Подобрать робастную линейную регрессию по окнам.

    Возвращает dict ``{x, y, slope, r2, n_windows, model}`` или ``None``,
    если данных недостаточно (меньше ``MIN_WINDOWS`` окон).
    """
    points = aggregate_windows(samples)
    if len(points) < MIN_WINDOWS:
        return None

    x = np.array([p[0] for p in points], dtype=float).reshape(-1, 1)
    y = np.array([p[1] for p in points], dtype=float)

    model = HuberRegressor()
    model.fit(x, y)

    return {
        "x": x.ravel(),
        "y": y,
        "slope": float(model.coef_[0]),
        "r2": float(model.score(x, y)),
        "n_windows": len(points),
        "model": model,
    }


def render_chart(user_id, category, period_days, trend):
    """Построить и сохранить график тренда; вернуть путь к файлу."""
    CHARTS_DIR.mkdir(parents=True, exist_ok=True)

    x, y = trend["x"], trend["y"]
    fig, ax = plt.subplots(figsize=(7.2, 4.2), dpi=120)

    ax.scatter(x, y, color="#10b981", zorder=3, label="Окна (2 недели)")
    xs = np.linspace(x.min(), x.max(), 100).reshape(-1, 1)
    ax.plot(xs.ravel(), trend["model"].predict(xs),
            color="#ef4444", linewidth=2, label="Линия тренда")

    if trend["slope"] > 0:
        direction = "прогресс"
    elif trend["slope"] < 0:
        direction = "регресс"
    else:
        direction = "стагнация"

    ax.set_title(f"{category}: тренд 1ПМ ({direction})")
    ax.set_xlabel("Номер окна (по 2 недели)")
    ax.set_ylabel("Нормализованный 1ПМ")
    ax.grid(True, alpha=0.3)
    ax.legend(loc="lower right")
    ax.text(0.02, 0.96, f"slope = {trend['slope']:.3f}\nR\u00b2 = {trend['r2']:.2f}",
            transform=ax.transAxes, va="top", fontsize=9,
            bbox=dict(boxstyle="round", facecolor="#f1f5f9", edgecolor="#e2e8f0"))
    fig.tight_layout()

    slug = CATEGORY_SLUGS.get(category, "cat")
    filename = f"report_{user_id}_{slug}_{period_days}d_{int(time.time())}.png"
    path = CHARTS_DIR / filename
    fig.savefig(path)
    plt.close(fig)
    return str(path)


def generate_report(tg_id, category, period_days):
    """Полный цикл: выборка -> тренд -> график -> запись в ``reports``.

    Возвращает dict ``{trend, chart_path}`` или ``None``, если данных мало.
    """
    samples = get_category_samples(tg_id, category, period_days)
    trend = build_trend(samples)
    if trend is None:
        return None

    chart_path = render_chart(tg_id, category, period_days, trend)
    insert_report(
        tg_id,
        category,
        period_days,
        WINDOW_DAYS,
        trend["n_windows"],
        trend["slope"],
        trend["r2"],
        METRIC,
        chart_path,
    )
    return {"trend": trend, "chart_path": chart_path}
