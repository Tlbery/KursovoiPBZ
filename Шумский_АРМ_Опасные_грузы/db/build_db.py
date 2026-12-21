# -*- coding: utf-8 -*-
"""Создание и пересоздание демонстрационной базы данных.

Команды:
    python db/build_db.py
    python db/build_db.py --force
"""
from __future__ import annotations

import argparse
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app import config  # noqa: E402
from app.db import build_database  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="Сборка базы данных АРМ")
    parser.add_argument("--force", action="store_true",
                        help="пересоздать существующую базу")
    parser.add_argument("--db", default=str(config.DB_PATH),
                        help="путь к файлу базы данных")
    args = parser.parse_args()
    path = Path(args.db)
    created = build_database(path, force=args.force or not path.exists())
    print("База создана" if created else "База уже существует (используйте --force)")
    print(f"Файл: {path}")
    conn = sqlite3.connect(path)
    try:
        for table in ("shipment", "dg_item", "inspection", "violation",
                      "incident", "staff", "un_number"):
            count = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
            print(f"  {table}: {count}")
    finally:
        conn.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
