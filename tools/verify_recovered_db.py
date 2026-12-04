"""Проверка восстановленных кандидатов fitness.db (после testdisk/photorec).

Использование:
    python tools/verify_recovered_db.py /dev/shm/recup/*.sqlite
    python tools/verify_recovered_db.py "recup/f*.sqlite"

Для каждого файла печатает: результат integrity_check, список таблиц и
количество строк в users/sessions/workouts. Помогает быстро найти нужную копию
(та, где integrity=ok и есть данные в workouts).
"""

import glob
import sqlite3
import sys


def check(path: str) -> None:
    try:
        conn = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    except sqlite3.Error as exc:
        print(f"[!] {path}: не открывается ({exc})")
        return
    try:
        tables = [
            r[0]
            for r in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            ).fetchall()
        ]
        integrity = conn.execute("PRAGMA integrity_check").fetchone()
        counts = {}
        for table in ("users", "sessions", "workouts"):
            if table in tables:
                counts[table] = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        ok = bool(integrity) and integrity[0] == "ok"
        mark = "OK" if ok and counts.get("workouts") else "??"
        print(f"[{mark}] {path}")
        print(f"     integrity: {integrity[0] if integrity else 'n/a'}")
        print(f"     tables:    {tables}")
        print(f"     counts:    {counts}")
    except sqlite3.Error as exc:
        print(f"[!] {path}: ошибка чтения ({exc})")
    finally:
        conn.close()


def main() -> None:
    patterns = sys.argv[1:]
    if not patterns:
        print("Укажи пути/маски, напр.:")
        print("  python tools/verify_recovered_db.py recup/*.sqlite")
        return
    files: list[str] = []
    for pattern in patterns:
        files.extend(glob.glob(pattern) or [pattern])
    for path in files:
        check(path)


if __name__ == "__main__":
    main()
