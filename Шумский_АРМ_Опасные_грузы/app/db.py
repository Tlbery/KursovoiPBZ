# -*- coding: utf-8 -*-
"""Работа с базой данных SQLite."""
from __future__ import annotations

import logging
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterable, Iterator, Sequence

from . import config

log = logging.getLogger(__name__)


class AppError(Exception):
    """Ошибка, текст которой можно показать пользователю."""

    def __init__(self, message: str, hint: str = ""):
        super().__init__(message)
        self.message = message
        self.hint = hint


def humanize_db_error(exc: Exception) -> str:
    text = str(exc)
    mapping = {
        "UNIQUE constraint failed: shipment.number":
            "Партия с таким номером уже существует.",
        "UNIQUE constraint failed: shipment.awb_no":
            "Партия с таким номером авианакладной уже существует.",
        "UNIQUE constraint failed: declaration.number":
            "Декларация с таким номером уже существует.",
        "UNIQUE constraint failed: dg_item.shipment_id, dg_item.un_id, "
        "dg_item.packing_group":
            "Такой опасный груз уже добавлен в партию.",
        "UNIQUE constraint failed: un_number.un_code":
            "Номер ООН уже есть в справочнике.",
        "UNIQUE constraint failed: location.code":
            "Место хранения с таким кодом уже существует.",
        "UNIQUE constraint failed: check_item.code":
            "Пункт чек-листа с таким кодом уже существует.",
        "FOREIGN KEY constraint failed":
            "Нельзя выполнить операцию: запись используется в связанных таблицах.",
        "CHECK constraint failed":
            "Нарушено ограничение целостности данных. Проверьте введённые значения.",
    }
    for key, value in mapping.items():
        if key in text:
            return value
    if "Недопустимый переход статуса" in text:
        return "Недопустимый переход статуса партии."
    if "Нельзя удалить допущенную партию" in text:
        return "Допущенную, загруженную или закрытую партию удалить нельзя."
    if "Результат завершённой проверки" in text:
        return "Результат завершённой проверки изменить нельзя."
    if "Грузоотправитель имеет неверный тип" in text:
        return "Выбранный контрагент не является грузоотправителем."
    if "Грузополучатель имеет неверный тип" in text:
        return "Выбранный контрагент не является грузополучателем."
    if "Перевозчик имеет неверный тип" in text:
        return "Выбранный контрагент не является перевозчиком."
    return "Операция с базой данных не выполнена. Проверьте введённые данные."


class Database:
    """Обёртка над sqlite3 с параметризованными запросами."""

    def __init__(self, path: Path | str = config.DB_PATH):
        self.path = Path(path)
        self._conn: sqlite3.Connection | None = None

    @property
    def connection(self) -> sqlite3.Connection:
        if self._conn is None:
            self.connect()
        assert self._conn is not None
        return self._conn

    def connect(self) -> sqlite3.Connection:
        if self._conn is not None:
            return self._conn
        if not self.path.exists():
            raise AppError(
                "Файл базы данных не найден.",
                f"Ожидался файл: {self.path}. Пересоздайте базу командой build_db.py.",
            )
        try:
            conn = sqlite3.connect(self.path, timeout=5.0)
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA foreign_keys = ON")
            conn.execute("PRAGMA busy_timeout = 5000")
            conn.execute("PRAGMA journal_mode = WAL")
            conn.create_function(
                "py_lower", 1,
                lambda value: value.lower() if isinstance(value, str) else value)
            self._conn = conn
            log.info("Подключение к БД: %s", self.path)
            return conn
        except sqlite3.Error as exc:
            log.exception("Не удалось подключиться к БД")
            raise AppError(
                "Не удалось подключиться к базе данных.",
                f"Файл: {self.path}. Проверьте права доступа и блокировку.",
            ) from exc

    def close(self) -> None:
        if self._conn is not None:
            self._conn.close()
            self._conn = None

    def query(self, sql: str, params: Sequence[Any] = ()) -> list[sqlite3.Row]:
        try:
            return list(self.connection.execute(sql, params).fetchall())
        except sqlite3.Error as exc:
            log.exception("Ошибка запроса: %s", sql)
            raise AppError(humanize_db_error(exc)) from exc

    def query_one(self, sql: str, params: Sequence[Any] = ()) -> sqlite3.Row | None:
        rows = self.query(sql, params)
        return rows[0] if rows else None

    def scalar(self, sql: str, params: Sequence[Any] = (), default: Any = None) -> Any:
        row = self.query_one(sql, params)
        return row[0] if row is not None else default

    def execute(self, sql: str, params: Sequence[Any] = ()) -> sqlite3.Cursor:
        try:
            return self.connection.execute(sql, params)
        except sqlite3.Error as exc:
            log.exception("Ошибка выполнения: %s", sql)
            raise AppError(humanize_db_error(exc)) from exc

    def executemany(self, sql: str, seq: Iterable[Sequence[Any]]) -> sqlite3.Cursor:
        try:
            return self.connection.executemany(sql, seq)
        except sqlite3.Error as exc:
            log.exception("Ошибка пакетного выполнения: %s", sql)
            raise AppError(humanize_db_error(exc)) from exc

    @contextmanager
    def transaction(self) -> Iterator[sqlite3.Connection]:
        conn = self.connection
        try:
            conn.execute("BEGIN IMMEDIATE")
            yield conn
            conn.commit()
        except AppError:
            conn.rollback()
            raise
        except sqlite3.Error as exc:
            conn.rollback()
            log.debug("Ошибка транзакции: %s", exc)
            raise AppError(humanize_db_error(exc)) from exc
        except Exception:
            conn.rollback()
            raise

    def health_check(self) -> tuple[bool, str]:
        try:
            count = self.scalar("SELECT COUNT(*) FROM shipment", default=0)
            return True, f"БД доступна, партий: {count}"
        except Exception as exc:
            log.exception("Проверка БД не пройдена")
            return False, humanize_db_error(exc)


def build_database(path: Path | str = config.DB_PATH, force: bool = False) -> bool:
    """Создаёт БД из schema.sql и seed.sql."""
    path = Path(path)
    if path.exists() and not force:
        log.info("База уже существует: %s", path)
        return False
    if not config.SCHEMA_PATH.exists():
        raise AppError("Не найден скрипт schema.sql.", str(config.SCHEMA_PATH))
    if not config.SEED_PATH.exists():
        raise AppError("Не найден скрипт seed.sql.", str(config.SEED_PATH))

    if path.exists():
        for suffix in ("", "-wal", "-shm"):
            p = Path(str(path) + suffix)
            if p.exists():
                p.unlink()
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    try:
        conn.executescript(config.SCHEMA_PATH.read_text(encoding="utf-8"))
        conn.executescript(config.SEED_PATH.read_text(encoding="utf-8"))
        conn.execute("PRAGMA user_version = 1")
        conn.commit()
        log.info("База создана: %s", path)
        return True
    except Exception:
        conn.close()
        for suffix in ("", "-wal", "-shm"):
            p = Path(str(path) + suffix)
            if p.exists():
                p.unlink()
        log.exception("Не удалось создать базу данных")
        raise
    finally:
        try:
            conn.close()
        except Exception:
            pass
