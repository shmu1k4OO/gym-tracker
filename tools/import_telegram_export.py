"""Восстановление данных бота из HTML-экспорта чата Telegram.

Реконструирует тренировочные сессии и подходы по сообщениям бота
(«Хорошей тренировки!» = создание сессии, «✅ Подход записан!» = подход,
«Тренировка завершена.» = завершение) и собирает SQLite-базу в схеме проекта.

Использование:
    python tools/import_telegram_export.py \
        --html messages.html --db fitness_restored.db \
        --tg-id 123456789 --name "Имя" --csv history_restored.csv
"""

import argparse
import csv
import html
import os
import re
import sys
from datetime import datetime

# Чтобы импортировать пакет app/ при запуске из папки tools/.
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

BOT_NAME = "Тренировки"


def parse_messages(path):
    """Разобрать экспорт в список {ts, sender, text}."""
    raw = open(path, encoding="utf-8").read()
    blocks = re.split(r'(?=<div class="message)', raw)
    messages = []
    current_sender = ""
    for block in blocks:
        if '<div class="text">' not in block:
            continue
        m_ts = re.search(r'title="(\d{2}\.\d{2}\.\d{4} \d{2}:\d{2}:\d{2})', block)
        if not m_ts:
            continue
        ts = datetime.strptime(m_ts.group(1), "%d.%m.%Y %H:%M:%S")
        m_from = re.search(r'<div class="from_name">\s*(.*?)\s*</div>', block, re.S)
        if m_from:
            current_sender = html.unescape(m_from.group(1)).strip()
        m_text = re.search(r'<div class="text">\s*(.*?)\s*</div>', block, re.S)
        text = m_text.group(1) if m_text else ""
        text = re.sub(r'<br\s*/?>', '\n', text)
        text = re.sub(r'<[^>]+>', '', text)
        text = html.unescape(text).strip()
        messages.append({"ts": ts, "sender": current_sender, "text": text})
    return messages


def parse_workout(text):
    """Извлечь упражнение/вес/повторы из сообщения «✅ Подход записан!»."""
    m_ex = re.search(r'Упражнение:\s*(.+)', text)
    m_w = re.search(r'Вес:\s*(\d+(?:[.,]\d+)?)', text)
    m_r = re.search(r'Повторения:\s*(\d+)', text)
    if not (m_ex and m_w and m_r):
        return None
    return {
        "exercise_ru": m_ex.group(1).strip(),
        "weight": float(m_w.group(1).replace(',', '.')),
        "reps": int(m_r.group(1)),
    }


def reconstruct(messages):
    """Собрать сессии с подходами, проходя сообщения по порядку."""
    sessions = []
    current = None
    last_user_text = ""
    for msg in messages:
        text = msg["text"]
        is_bot = msg["sender"] == BOT_NAME
        if is_bot and text == "Хорошей тренировки!":
            current = {"name": last_user_text or "Тренировка",
                       "start": msg["ts"], "end": None, "workouts": []}
            sessions.append(current)
        elif is_bot and text.startswith("✅ Подход записан!"):
            workout = parse_workout(text)
            if workout and current is not None:
                workout["date"] = msg["ts"]
                current["workouts"].append(workout)
        elif is_bot and text == "Тренировка завершена.":
            if current is not None:
                current["end"] = msg["ts"]
            current = None
        elif not is_bot and text:
            last_user_text = text
    return sessions


def brzycki(weight, reps):
    if weight <= 0 or reps <= 0 or reps > 12:
        return 0.0
    return round(weight * 36 / (37 - reps), 1)


def build_db(sessions, db_path, tg_id, name, csv_path):
    """Собрать SQLite-базу проекта из восстановленных сессий."""
    os.environ.setdefault("BOT_TOKEN", "dummy")
    os.environ["DB_PATH"] = db_path
    if os.path.exists(db_path):
        os.remove(db_path)  # стартуем с чистой базы

    from app.constants import EXERCISE_NAMES
    from app import db

    reverse = {ru: ex_id for ex_id, ru in EXERCISE_NAMES.items()}
    all_ru = sorted({w["exercise_ru"] for s in sessions for w in s["workouts"]})

    db.init_db()  # схема + сидирование справочника упражнений

    with db.get_db() as conn:
        conn.execute(
            '''INSERT OR IGNORE INTO users
               (tg_id, name, age, weight, height, gender, experience_months, level)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)''',
            (tg_id, name, 20, 77.5, 180, "М", 40, "intermediate"),
        )

        unmatched, slug_seen = [], set()
        for ru in all_ru:
            if ru in reverse:
                continue
            base = "imported_" + re.sub(r'\W+', '_', ru).strip('_').lower()[:40]
            ex_id, i = base, 2
            while ex_id in slug_seen:
                ex_id = f"{base}_{i}"
                i += 1
            slug_seen.add(ex_id)
            conn.execute(
                '''INSERT OR IGNORE INTO exercises
                   (id, name, muscle_group, equipment, difficulty_coeff, is_bodyweight)
                   VALUES (?, ?, 'Прочее', 'Разное', 1.0, 0)''',
                (ex_id, ru),
            )
            reverse[ru] = ex_id
            unmatched.append(ru)

        sessions_n = sets_n = 0
        csv_rows = []
        for s in sessions:
            if not s["workouts"]:
                continue
            end = s["end"] or s["start"]
            duration = int((end - s["start"]).total_seconds() // 60)
            cur = conn.execute(
                '''INSERT INTO sessions
                   (user_id, name, start_time, end_time, duration_min, is_active)
                   VALUES (?, ?, ?, ?, ?, 0)''',
                (tg_id, s["name"],
                 s["start"].strftime("%Y-%m-%d %H:%M:%S"),
                 end.strftime("%Y-%m-%d %H:%M:%S"),
                 duration),
            )
            sid = cur.lastrowid
            sessions_n += 1
            for w in s["workouts"]:
                ex_id = reverse[w["exercise_ru"]]
                is_bw = 1 if ex_id == "pull-ups" else 0
                est = brzycki(w["weight"], w["reps"])
                conn.execute(
                    '''INSERT INTO workouts
                       (session_id, exercise_id, weight, added_weight, is_bodyweight, reps, est_1rm, date)
                       VALUES (?, ?, ?, 0, ?, ?, ?, ?)''',
                    (sid, ex_id, w["weight"], is_bw, w["reps"], est,
                     w["date"].strftime("%Y-%m-%d %H:%M:%S")),
                )
                sets_n += 1
                csv_rows.append([s["name"], s["start"].strftime("%Y-%m-%d"),
                                 w["exercise_ru"], w["weight"], w["reps"], est])

    if csv_path:
        with open(csv_path, "w", encoding="utf-8-sig", newline="") as f:
            writer = csv.writer(f, delimiter=";")
            writer.writerow(["session", "date", "exercise", "weight", "reps", "est_1rm"])
            writer.writerows(csv_rows)

    return sessions_n, sets_n, unmatched


def main():
    parser = argparse.ArgumentParser(description="Импорт истории из экспорта Telegram")
    parser.add_argument("--html", default="messages.html")
    parser.add_argument("--db", default="fitness_restored.db")
    parser.add_argument("--csv", default="history_restored.csv")
    parser.add_argument("--tg-id", type=int, default=0)
    parser.add_argument("--name", default="Имя")
    args = parser.parse_args()

    messages = parse_messages(args.html)
    print(f"Сообщений разобрано: {len(messages)}")
    sessions = reconstruct(messages)
    total_sets = sum(len(s["workouts"]) for s in sessions)
    print(f"Сессий найдено: {len(sessions)} (с подходами: {sum(1 for s in sessions if s['workouts'])})")
    print(f"Подходов найдено: {total_sets}")

    sessions_n, sets_n, unmatched = build_db(sessions, args.db, args.tg_id, args.name, args.csv)
    print(f"Импортировано сессий: {sessions_n}, подходов: {sets_n}")
    if unmatched:
        print("Не сопоставлены со справочником (добавлены как 'Прочее'):", unmatched)
    print(f"БД: {args.db} | CSV: {args.csv}")


if __name__ == "__main__":
    main()
