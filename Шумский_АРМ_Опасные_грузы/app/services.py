# -*- coding: utf-8 -*-
"""Бизнес-логика АРМ инспектора по опасным грузам."""
from __future__ import annotations

import csv
import logging
import sqlite3
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any, Iterable, Sequence

from . import config
from .db import AppError, Database

log = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Вспомогательные функции
# ---------------------------------------------------------------------------
def format_date(value: str | None) -> str:
    if not value:
        return "-"
    try:
        return datetime.strptime(value[:10], "%Y-%m-%d").strftime(config.DATE_FMT)
    except ValueError:
        return value


def format_dt(value: str | None) -> str:
    if not value:
        return "-"
    try:
        return datetime.strptime(value[:16], "%Y-%m-%d %H:%M").strftime(config.DT_FMT)
    except ValueError:
        try:
            return datetime.strptime(value[:10], "%Y-%m-%d").strftime(config.DATE_FMT)
        except ValueError:
            return value


def parse_date(text: str, field: str = "дата") -> str:
    text = (text or "").strip()
    if not text:
        raise AppError(f"Не заполнено поле «{field}».", "Укажите дату в формате ДД.ММ.ГГГГ.")
    for fmt in ("%d.%m.%Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(text, fmt).strftime("%Y-%m-%d")
        except ValueError:
            continue
    raise AppError(f"Некорректная дата в поле «{field}».",
                   "Используйте формат ДД.ММ.ГГГГ, например 15.12.2026.")


def parse_dt(text: str, field: str = "дата и время") -> str:
    text = (text or "").strip()
    if not text:
        raise AppError(f"Не заполнено поле «{field}».",
                       "Укажите дату и время в формате ДД.ММ.ГГГГ ЧЧ:ММ.")
    for fmt in ("%d.%m.%Y %H:%M", "%Y-%m-%d %H:%M"):
        try:
            return datetime.strptime(text, fmt).strftime("%Y-%m-%d %H:%M")
        except ValueError:
            continue
    raise AppError(f"Некорректные дата и время в поле «{field}».",
                   "Используйте формат ДД.ММ.ГГГГ ЧЧ:ММ.")


def today_iso() -> str:
    return date.today().isoformat()


def month_bounds(period: str) -> tuple[str, str]:
    """Возвращает начало и конец периода: month, quarter, year, all."""
    today = date.today()
    if period == "month":
        start = today.replace(day=1)
        end = today
    elif period == "quarter":
        q = (today.month - 1) // 3
        start = date(today.year, q * 3 + 1, 1)
        end = today
    elif period == "year":
        start = date(today.year, 1, 1)
        end = today
    else:
        start = date(2000, 1, 1)
        end = today
    return start.isoformat(), end.isoformat()


# ---------------------------------------------------------------------------
# Сервис
# ---------------------------------------------------------------------------
class DgService:
    def __init__(self, db: Database):
        self.db = db

    # --- сводка ---------------------------------------------------------
    def dashboard(self) -> dict[str, int]:
        row = self.db.query_one(
            """SELECT
                   (SELECT COUNT(*) FROM shipment) AS shipments,
                   (SELECT COUNT(*) FROM shipment
                     WHERE status IN ('зарегистрирована', 'на проверке')) AS active,
                   (SELECT COUNT(*) FROM dg_item) AS items,
                   (SELECT COUNT(*) FROM violation
                     WHERE status IN ('открыто', 'просрочено')) AS violations,
                   (SELECT COUNT(*) FROM incident
                     WHERE status = 'расследуется') AS incidents,
                   (SELECT COUNT(*) FROM v_training_status
                     WHERE state = 'просрочено') AS expired_training""")
        return dict(row) if row else {}

    # --- справочники ----------------------------------------------------
    def classes(self) -> list[sqlite3.Row]:
        return self.db.query("SELECT * FROM dg_class ORDER BY id")

    def un_numbers(self, search: str = "") -> list[sqlite3.Row]:
        sql = """SELECT u.*, c.code AS class_code, c.name AS class_name
                   FROM un_number u
                   JOIN dg_class c ON c.id = u.class_id"""
        params: list[Any] = []
        if search.strip():
            pattern = f"%{search.strip()}%"
            sql += (" WHERE py_lower(u.un_code) LIKE py_lower(?)"
                    "    OR py_lower(u.proper_name) LIKE py_lower(?)")
            params += [pattern, pattern]
        sql += " ORDER BY u.un_code"
        return self.db.query(sql, params)

    def locations(self) -> list[sqlite3.Row]:
        return self.db.query("SELECT * FROM location ORDER BY code")

    def counterparties(self, kind: str = "") -> list[sqlite3.Row]:
        if kind:
            return self.db.query(
                "SELECT * FROM counterparty WHERE kind = ? ORDER BY name", (kind,))
        return self.db.query("SELECT * FROM counterparty ORDER BY kind, name")

    def staff(self, active_only: bool = False) -> list[sqlite3.Row]:
        sql = "SELECT * FROM staff"
        if active_only:
            sql += " WHERE active = 1"
        sql += " ORDER BY full_name"
        return self.db.query(sql)

    def check_items(self) -> list[sqlite3.Row]:
        return self.db.query("SELECT * FROM check_item ORDER BY category, code")

    def trainings(self) -> list[sqlite3.Row]:
        return self.db.query("SELECT * FROM v_training_status ORDER BY valid_until")

    # --- партии ---------------------------------------------------------
    def list_shipments(self, search: str = "", status: str = "",
                       class_code: str = "", date_from: str = "",
                       date_to: str = "", order: str = "date_desc") -> list[sqlite3.Row]:
        where = ["1 = 1"]
        params: list[Any] = []
        if search.strip():
            pattern = f"%{search.strip()}%"
            where.append("(py_lower(number) LIKE py_lower(?)"
                         " OR py_lower(awb_no) LIKE py_lower(?)"
                         " OR py_lower(shipper) LIKE py_lower(?)"
                         " OR py_lower(consignee) LIKE py_lower(?)"
                         " OR py_lower(flight_no) LIKE py_lower(?))")
            params += [pattern] * 5
        if status:
            where.append("status = ?")
            params.append(status)
        if class_code:
            where.append("max_class_code = ?")
            params.append(class_code)
        if date_from:
            where.append("accepted_at >= ?")
            params.append(date_from)
        if date_to:
            where.append("accepted_at <= ?")
            params.append(date_to)
        orders = {
            "date_desc": "accepted_at DESC, number DESC",
            "date_asc": "accepted_at ASC, number ASC",
            "weight_desc": "total_weight_kg DESC",
            "status": "status, accepted_at DESC",
        }
        sql = ("SELECT * FROM v_shipment_summary WHERE " + " AND ".join(where) +
               " ORDER BY " + orders.get(order, orders["date_desc"]))
        return self.db.query(sql, params)

    def get_shipment(self, shipment_id: int) -> sqlite3.Row:
        row = self.db.query_one(
            "SELECT * FROM v_shipment_summary WHERE id = ?", (shipment_id,))
        if row is None:
            raise AppError("Партия не найдена.", "Обновите список и повторите выбор.")
        return row

    def shipment_items(self, shipment_id: int) -> list[sqlite3.Row]:
        return self.db.query(
            "SELECT * FROM v_item_details WHERE shipment_id = ? ORDER BY id",
            (shipment_id,))

    def shipment_inspections(self, shipment_id: int) -> list[sqlite3.Row]:
        return self.db.query(
            "SELECT * FROM v_inspection_summary WHERE shipment_id = ? "
            "ORDER BY started_at DESC", (shipment_id,))

    def shipment_history(self, shipment_id: int) -> list[sqlite3.Row]:
        return self.db.query(
            "SELECT * FROM shipment_status_history WHERE shipment_id = ? "
            "ORDER BY changed_at, id", (shipment_id,))

    def next_shipment_number(self) -> str:
        value = self.db.scalar(
            """SELECT COALESCE(MAX(CAST(substr(number, 9) AS INTEGER)), 0) + 1
                 FROM shipment WHERE number LIKE 'ПГ-2026-%'""", default=1)
        return f"ПГ-2026-{int(value):03d}"

    def next_awb(self) -> str:
        value = self.db.scalar(
            """SELECT COALESCE(MAX(CAST(substr(awb_no, 10) AS INTEGER)), 0) + 1
                 FROM shipment WHERE awb_no LIKE '123-45678%'""", default=1)
        return f"123-45678{int(value):03d}"

    def create_shipment(self, data: dict[str, Any]) -> int:
        number = (data.get("number") or "").strip() or self.next_shipment_number()
        awb = (data.get("awb_no") or "").strip() or self.next_awb()
        accepted = data.get("accepted_at") or today_iso()
        if data.get("accepted_at_text"):
            accepted = parse_date(data["accepted_at_text"], "дата приёма")
        if not data.get("flight_no", "").strip():
            raise AppError("Не указан номер рейса.")
        if not data.get("destination", "").strip():
            raise AppError("Не указан аэропорт назначения.")
        with self.db.transaction() as conn:
            cur = conn.execute(
                """INSERT INTO shipment
                   (number, awb_no, accepted_at, flight_no, destination,
                    shipper_id, consignee_id, carrier_id, location_id,
                    total_places, total_weight_kg, status, notes,
                    created_at, updated_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 0, 0,
                           'зарегистрирована', ?, datetime('now','localtime'), datetime('now','localtime'))""",
                (number, awb, accepted, data["flight_no"].strip(),
                 data["destination"].strip(), data["shipper_id"],
                 data["consignee_id"], data["carrier_id"],
                 data.get("location_id"), data.get("notes", "")))
            shipment_id = int(cur.lastrowid)
            declaration_no = f"ДГ-2026-{number[-3:]}"
            conn.execute(
                """INSERT INTO declaration
                   (shipment_id, number, signed_at, verified, status, notes)
                   VALUES (?, ?, ?, 0, 'не проверена', '')""",
                (shipment_id, declaration_no, accepted))
            return shipment_id

    def update_shipment(self, shipment_id: int, data: dict[str, Any]) -> None:
        current = self.db.query_one(
            "SELECT status FROM shipment WHERE id = ?", (shipment_id,))
        if current is None:
            raise AppError("Партия не найдена.")
        if current["status"] not in ("зарегистрирована", "на проверке"):
            raise AppError(
                "Нельзя изменить партию после допуска или отклонения.",
                "Редактирование доступно только до принятия решения по партии.")
        accepted = data.get("accepted_at") or today_iso()
        if data.get("accepted_at_text"):
            accepted = parse_date(data["accepted_at_text"], "дата приёма")
        with self.db.transaction() as conn:
            conn.execute(
                """UPDATE shipment
                      SET number = ?, awb_no = ?, accepted_at = ?,
                          flight_no = ?, destination = ?, shipper_id = ?,
                          consignee_id = ?, carrier_id = ?, location_id = ?,
                          notes = ?, updated_at = datetime('now','localtime')
                    WHERE id = ?""",
                (data["number"].strip(), data["awb_no"].strip(), accepted,
                 data["flight_no"].strip(), data["destination"].strip(),
                 data["shipper_id"], data["consignee_id"], data["carrier_id"],
                 data.get("location_id"), data.get("notes", ""), shipment_id))

    def delete_shipment(self, shipment_id: int) -> None:
        with self.db.transaction() as conn:
            conn.execute("DELETE FROM shipment WHERE id = ?", (shipment_id,))

    def set_shipment_status(self, shipment_id: int, status: str,
                            comment: str = "") -> None:
        with self.db.transaction() as conn:
            conn.execute(
                "UPDATE shipment SET status = ?, updated_at = datetime('now','localtime') "
                "WHERE id = ?", (status, shipment_id))
            conn.execute(
                "UPDATE shipment_status_history SET comment = ? "
                "WHERE id = (SELECT MAX(id) FROM shipment_status_history "
                "             WHERE shipment_id = ?)",
                (comment or "Изменение статуса", shipment_id))
            if status == "допущена":
                conn.execute("UPDATE dg_item SET status = 'допущен' "
                             "WHERE shipment_id = ?", (shipment_id,))
            elif status == "отклонена":
                conn.execute("UPDATE dg_item SET status = 'отклонен' "
                             "WHERE shipment_id = ?", (shipment_id,))

    # --- грузовые места -------------------------------------------------
    def add_item(self, shipment_id: int, data: dict[str, Any]) -> int:
        shipment = self.db.query_one(
            "SELECT status FROM shipment WHERE id = ?", (shipment_id,))
        if shipment is None:
            raise AppError("Партия не найдена.")
        if shipment["status"] not in ("зарегистрирована", "на проверке"):
            raise AppError(
                "Нельзя добавить груз в партию после допуска.",
                "Состав груза доступен для изменения только до допуска партии.")
        un = self.db.query_one("SELECT * FROM un_number WHERE id = ?",
                               (data["un_id"],))
        if un is None:
            raise AppError("Выбранный номер ООН не найден.")
        packing_group = data.get("packing_group") or un["packing_group"]
        if un["packing_group"] != "-" and packing_group != un["packing_group"]:
            raise AppError(
                "Группа упаковки не соответствует номеру ООН.",
                f"Для {un['un_code']} допустима группа {un['packing_group']}.")
        if float(data["net_weight_kg"]) > float(data["gross_weight_kg"]):
            raise AppError("Масса нетто не может быть больше массы брутто.")
        with self.db.transaction() as conn:
            cur = conn.execute(
                """INSERT INTO dg_item
                   (shipment_id, un_id, places, gross_weight_kg, net_weight_kg,
                    packing_type, packing_group, marking_ok, labels_ok,
                    emergency_card, location_id, status, notes)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'ожидает', ?)""",
                (shipment_id, data["un_id"], int(data["places"]),
                 float(data["gross_weight_kg"]), float(data["net_weight_kg"]),
                 data["packing_type"], packing_group,
                 int(data.get("marking_ok", 0)), int(data.get("labels_ok", 0)),
                 data.get("emergency_card", ""), data.get("location_id"),
                 data.get("notes", "")))
            item_id = int(cur.lastrowid)
            self._recalc_totals(conn, shipment_id)
            return item_id

    def update_item(self, item_id: int, data: dict[str, Any]) -> None:
        item = self.db.query_one(
            """SELECT i.*, s.status AS shipment_status
                 FROM dg_item i JOIN shipment s ON s.id = i.shipment_id
                WHERE i.id = ?""", (item_id,))
        if item is None:
            raise AppError("Грузовое место не найдено.")
        if item["shipment_status"] not in ("зарегистрирована", "на проверке"):
            raise AppError(
                "Нельзя изменить груз после допуска партии.",
                "Состав груза доступен для изменения только до допуска партии.")
        if float(data["net_weight_kg"]) > float(data["gross_weight_kg"]):
            raise AppError("Масса нетто не может быть больше массы брутто.")
        with self.db.transaction() as conn:
            conn.execute(
                """UPDATE dg_item
                      SET un_id = ?, places = ?, gross_weight_kg = ?,
                          net_weight_kg = ?, packing_type = ?, packing_group = ?,
                          marking_ok = ?, labels_ok = ?, emergency_card = ?,
                          location_id = ?, notes = ?
                    WHERE id = ?""",
                (data["un_id"], int(data["places"]),
                 float(data["gross_weight_kg"]), float(data["net_weight_kg"]),
                 data["packing_type"], data["packing_group"],
                 int(data.get("marking_ok", 0)), int(data.get("labels_ok", 0)),
                 data.get("emergency_card", ""), data.get("location_id"),
                 data.get("notes", ""), item_id))
            self._recalc_totals(conn, item["shipment_id"])

    def delete_item(self, item_id: int) -> None:
        item = self.db.query_one(
            """SELECT i.*, s.status AS shipment_status
                 FROM dg_item i JOIN shipment s ON s.id = i.shipment_id
                WHERE i.id = ?""", (item_id,))
        if item is None:
            raise AppError("Грузовое место не найдено.")
        if item["shipment_status"] not in ("зарегистрирована", "на проверке"):
            raise AppError(
                "Нельзя удалить груз после допуска партии.",
                "Состав груза доступен для изменения только до допуска партии.")
        with self.db.transaction() as conn:
            conn.execute("DELETE FROM dg_item WHERE id = ?", (item_id,))
            self._recalc_totals(conn, item["shipment_id"])

    @staticmethod
    def _recalc_totals(conn: sqlite3.Connection, shipment_id: int) -> None:
        conn.execute(
            """UPDATE shipment
                  SET total_places = (SELECT COALESCE(SUM(places), 0)
                                        FROM dg_item WHERE shipment_id = ?),
                      total_weight_kg = (SELECT COALESCE(SUM(gross_weight_kg), 0)
                                           FROM dg_item WHERE shipment_id = ?),
                      updated_at = datetime('now','localtime')
                WHERE id = ?""", (shipment_id, shipment_id, shipment_id))

    # --- проверки -------------------------------------------------------
    def list_inspections(self, search: str = "", result: str = "",
                         kind: str = "", date_from: str = "",
                         date_to: str = "") -> list[sqlite3.Row]:
        where = ["1 = 1"]
        params: list[Any] = []
        if search.strip():
            pattern = f"%{search.strip()}%"
            where.append("(py_lower(shipment_number) LIKE py_lower(?)"
                         " OR py_lower(inspector) LIKE py_lower(?))")
            params += [pattern, pattern]
        if result:
            where.append("result = ?")
            params.append(result)
        if kind:
            where.append("kind = ?")
            params.append(kind)
        if date_from:
            where.append("substr(started_at, 1, 10) >= ?")
            params.append(date_from)
        if date_to:
            where.append("substr(started_at, 1, 10) <= ?")
            params.append(date_to)
        sql = ("SELECT * FROM v_inspection_summary WHERE " + " AND ".join(where) +
               " ORDER BY started_at DESC")
        return self.db.query(sql, params)

    def get_inspection(self, inspection_id: int) -> sqlite3.Row:
        row = self.db.query_one(
            "SELECT * FROM v_inspection_summary WHERE id = ?", (inspection_id,))
        if row is None:
            raise AppError("Проверка не найдена.")
        return row

    def inspection_checks(self, inspection_id: int) -> list[sqlite3.Row]:
        return self.db.query(
            """SELECT ic.*, ci.code, ci.category, ci.text, ci.reference,
                      ci.critical
                 FROM inspection_check ic
                 JOIN check_item ci ON ci.id = ic.check_item_id
                WHERE ic.inspection_id = ?
                ORDER BY ci.category, ci.code""", (inspection_id,))

    def inspection_violations(self, inspection_id: int) -> list[sqlite3.Row]:
        return self.db.query(
            """SELECT v.*, ci.code, ci.text
                 FROM violation v
                 JOIN check_item ci ON ci.id = v.check_item_id
                WHERE v.inspection_id = ?
                ORDER BY v.id""", (inspection_id,))

    def create_inspection(self, shipment_id: int, inspector_id: int,
                          kind: str, started_at: str, notes: str = "") -> int:
        if not started_at:
            raise AppError("Не указаны дата и время проверки.")
        try:
            started_dt = datetime.fromisoformat(started_at)
        except ValueError as exc:
            raise AppError("Некорректные дата и время проверки.",
                           "Используйте формат ДД.ММ.ГГГГ ЧЧ:ММ.") from exc
        if started_dt > datetime.now() + timedelta(minutes=5):
            raise AppError("Дата и время проверки не могут быть в будущем.",
                           "Укажите фактическое время начала проверки.")
        with self.db.transaction() as conn:
            shipment = conn.execute(
                "SELECT status FROM shipment WHERE id = ?", (shipment_id,)).fetchone()
            if shipment is None:
                raise AppError("Партия не найдена.")
            if shipment["status"] not in ("зарегистрирована", "на проверке"):
                raise AppError(
                    "Нельзя создать проверку для партии в текущем статусе.",
                    "Проверка доступна для зарегистрированной партии "
                    "или партии на проверке.")
            if shipment["status"] == "зарегистрирована":
                conn.execute(
                    "UPDATE shipment SET status = 'на проверке', "
                    "updated_at = datetime('now','localtime') WHERE id = ?", (shipment_id,))
            cur = conn.execute(
                """INSERT INTO inspection
                   (shipment_id, inspector_id, kind, started_at, finished_at,
                    result, notes)
                   VALUES (?, ?, ?, ?, NULL, 'не завершена', ?)""",
                (shipment_id, inspector_id, kind, started_at, notes))
            inspection_id = int(cur.lastrowid)
            conn.executemany(
                """INSERT INTO inspection_check
                   (inspection_id, check_item_id, result, comment)
                   VALUES (?, ?, 'не применимо', '')""",
                [(inspection_id, row["id"]) for row in
                 conn.execute("SELECT id FROM check_item").fetchall()])
            return inspection_id

    def finish_inspection(self, inspection_id: int,
                          results: dict[int, tuple[str, str]],
                          notes: str = "") -> str:
        """Сохраняет результаты чек-листа и завершает проверку."""
        with self.db.transaction() as conn:
            inspection = conn.execute(
                "SELECT * FROM inspection WHERE id = ?", (inspection_id,)).fetchone()
            if inspection is None:
                raise AppError("Проверка не найдена.")
            if inspection["result"] != "не завершена":
                raise AppError("Проверка уже завершена.")
            for check_item_id, (result, comment) in results.items():
                if result not in ("соответствует", "не соответствует",
                                  "не применимо"):
                    raise AppError("Недопустимый результат пункта чек-листа.")
                conn.execute(
                    """UPDATE inspection_check
                          SET result = ?, comment = ?
                        WHERE inspection_id = ? AND check_item_id = ?""",
                    (result, comment, inspection_id, check_item_id))
            failed_critical = conn.execute(
                """SELECT COUNT(*)
                     FROM inspection_check ic
                     JOIN check_item ci ON ci.id = ic.check_item_id
                    WHERE ic.inspection_id = ?
                      AND ic.result = 'не соответствует'
                      AND ci.critical = 1""", (inspection_id,)).fetchone()[0]
            failed_any = conn.execute(
                """SELECT COUNT(*) FROM inspection_check
                    WHERE inspection_id = ?
                      AND result = 'не соответствует'""",
                (inspection_id,)).fetchone()[0]
            if failed_critical:
                inspection_result = "не соответствует"
                shipment_status = "отклонена"
            elif failed_any:
                inspection_result = "замечания"
                shipment_status = "допущена"
            else:
                inspection_result = "соответствует"
                shipment_status = "допущена"
            conn.execute(
                """UPDATE inspection
                      SET result = ?, finished_at = datetime('now','localtime'), notes = ?
                    WHERE id = ?""",
                (inspection_result, notes, inspection_id))
            shipment = conn.execute(
                "SELECT status FROM shipment WHERE id = ?",
                (inspection["shipment_id"],)).fetchone()
            if shipment["status"] == "зарегистрирована":
                conn.execute(
                    "UPDATE shipment SET status = 'на проверке' WHERE id = ?",
                    (inspection["shipment_id"],))
            if shipment["status"] in ("зарегистрирована", "на проверке"):
                conn.execute(
                    "UPDATE shipment SET status = ?, updated_at = datetime('now','localtime') "
                    "WHERE id = ?", (shipment_status, inspection["shipment_id"]))
                item_status = "отклонен" if shipment_status == "отклонена" else "допущен"
                conn.execute(
                    "UPDATE dg_item SET status = ? WHERE shipment_id = ?",
                    (item_status, inspection["shipment_id"]))
            return inspection_result

    # --- нарушения ------------------------------------------------------
    def list_violations(self, status: str = "", severity: str = "",
                        search: str = "") -> list[sqlite3.Row]:
        where = ["1 = 1"]
        params: list[Any] = []
        if status:
            where.append("status = ?")
            params.append(status)
        if severity:
            where.append("severity = ?")
            params.append(severity)
        if search.strip():
            pattern = f"%{search.strip()}%"
            where.append("(py_lower(shipment_number) LIKE py_lower(?)"
                         " OR py_lower(description) LIKE py_lower(?)"
                         " OR py_lower(check_code) LIKE py_lower(?))")
            params += [pattern, pattern, pattern]
        sql = ("SELECT * FROM v_open_violations WHERE " + " AND ".join(where) +
               " ORDER BY days_overdue DESC, due_date")
        rows = self.db.query(sql, params)
        if status in ("устранено", "отменено"):
            sql2 = ("SELECT v.*, s.number AS shipment_number, ci.code AS check_code, "
                    "ci.text AS check_text, st.full_name AS inspector, 0 AS days_overdue "
                    "FROM violation v "
                    "JOIN inspection ins ON ins.id = v.inspection_id "
                    "JOIN shipment s ON s.id = ins.shipment_id "
                    "JOIN check_item ci ON ci.id = v.check_item_id "
                    "JOIN staff st ON st.id = ins.inspector_id "
                    "WHERE v.status = ? ORDER BY v.due_date DESC")
            return self.db.query(sql2, (status,))
        return rows

    def get_violation(self, violation_id: int) -> sqlite3.Row:
        row = self.db.query_one(
            """SELECT v.*, s.number AS shipment_number, s.id AS shipment_id,
                      ci.code AS check_code, ci.text AS check_text,
                      st.full_name AS inspector,
                      ins.started_at AS inspection_started
                 FROM violation v
                 JOIN inspection ins ON ins.id = v.inspection_id
                 JOIN shipment s ON s.id = ins.shipment_id
                 JOIN check_item ci ON ci.id = v.check_item_id
                 JOIN staff st ON st.id = ins.inspector_id
                WHERE v.id = ?""", (violation_id,))
        if row is None:
            raise AppError("Нарушение не найдено.")
        return row

    def violation_counters(self) -> dict[str, int]:
        row = self.db.query_one(
            """SELECT
                   SUM(CASE WHEN status = 'открыто' THEN 1 ELSE 0 END) AS open,
                   SUM(CASE WHEN status = 'просрочено' THEN 1 ELSE 0 END) AS overdue,
                   SUM(CASE WHEN status = 'устранено' THEN 1 ELSE 0 END) AS resolved
                 FROM violation""")
        return dict(row) if row else {}

    def resolve_violation(self, violation_id: int, resolution: str) -> None:
        if not resolution.strip():
            raise AppError("Укажите, какие меры приняты для устранения нарушения.")
        with self.db.transaction() as conn:
            violation = conn.execute(
                "SELECT status FROM violation WHERE id = ?", (violation_id,)).fetchone()
            if violation is None:
                raise AppError("Нарушение не найдено.")
            if violation["status"] not in ("открыто", "просрочено"):
                raise AppError("Нарушение уже закрыто.")
            conn.execute(
                """UPDATE violation
                      SET status = 'устранено', resolved_at = datetime('now','localtime'),
                          resolution = ?
                    WHERE id = ?""", (resolution.strip(), violation_id))

    # --- инциденты ------------------------------------------------------
    def list_incidents(self, search: str = "", status: str = "") -> list[sqlite3.Row]:
        where = ["1 = 1"]
        params: list[Any] = []
        if status:
            where.append("i.status = ?")
            params.append(status)
        if search.strip():
            pattern = f"%{search.strip()}%"
            where.append("(py_lower(i.description) LIKE py_lower(?)"
                         " OR py_lower(s.number) LIKE py_lower(?))")
            params += [pattern, pattern]
        sql = ("SELECT i.*, s.number AS shipment_number, l.code AS location_code "
               "FROM incident i "
               "LEFT JOIN shipment s ON s.id = i.shipment_id "
               "LEFT JOIN location l ON l.id = i.location_id "
               "WHERE " + " AND ".join(where) +
               " ORDER BY i.occurred_at DESC")
        return self.db.query(sql, params)

    def get_incident(self, incident_id: int) -> sqlite3.Row:
        row = self.db.query_one(
            """SELECT i.*, s.number AS shipment_number, l.code AS location_code
                 FROM incident i
                 LEFT JOIN shipment s ON s.id = i.shipment_id
                 LEFT JOIN location l ON l.id = i.location_id
                WHERE i.id = ?""", (incident_id,))
        if row is None:
            raise AppError("Инцидент не найден.")
        return row

    def create_incident(self, data: dict[str, Any]) -> int:
        occurred = data.get("occurred_at") or datetime.now().strftime("%Y-%m-%d %H:%M")
        if data.get("occurred_at_text"):
            occurred = parse_dt(data["occurred_at_text"], "дата инцидента")
        if not data.get("description", "").strip():
            raise AppError("Опишите обстоятельства инцидента.")
        with self.db.transaction() as conn:
            cur = conn.execute(
                """INSERT INTO incident
                   (shipment_id, occurred_at, kind, location_id, description,
                    consequences, injured, damage_rub, status, notes)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'расследуется', ?)""",
                (data.get("shipment_id"), occurred, data["kind"],
                 data.get("location_id"), data["description"].strip(),
                 data.get("consequences", ""), int(data.get("injured", 0)),
                 float(data.get("damage_rub", 0)), data.get("notes", "")))
            return int(cur.lastrowid)

    def close_incident(self, incident_id: int, notes: str = "") -> None:
        with self.db.transaction() as conn:
            conn.execute(
                """UPDATE incident
                      SET status = 'закрыт', closed_at = datetime('now','localtime'), notes = ?
                    WHERE id = ? AND status = 'расследуется'""",
                (notes, incident_id))

    # --- отчёты ---------------------------------------------------------
    def report_operational(self, date_from: str = "", date_to: str = "",
                           status: str = "") -> list[sqlite3.Row]:
        where = ["1 = 1"]
        params: list[Any] = []
        if date_from:
            where.append("accepted_at >= ?")
            params.append(date_from)
        if date_to:
            where.append("accepted_at <= ?")
            params.append(date_to)
        if status:
            where.append("status = ?")
            params.append(status)
        sql = ("SELECT number, accepted_at, flight_no, destination, shipper, "
               "status, total_places, total_weight_kg, item_count, "
               "violation_count, last_result "
               "FROM v_shipment_summary WHERE " + " AND ".join(where) +
               " ORDER BY accepted_at DESC")
        return self.db.query(sql, params)

    def report_summary(self, date_from: str = "", date_to: str = "",
                       group: str = "class") -> list[sqlite3.Row]:
        if group == "month":
            sql = """SELECT substr(s.accepted_at, 1, 7) AS grp,
                            COUNT(*) AS shipments,
                            (SELECT COUNT(*)
                               FROM dg_item i
                               JOIN shipment s2 ON s2.id = i.shipment_id
                              WHERE substr(s2.accepted_at, 1, 7) =
                                    substr(s.accepted_at, 1, 7)
                                AND s2.accepted_at BETWEEN ? AND ?) AS items,
                            COALESCE(SUM(s.total_places), 0) AS places,
                            COALESCE(SUM(s.total_weight_kg), 0) AS weight,
                            (SELECT COUNT(*)
                               FROM violation v
                               JOIN inspection ins ON ins.id = v.inspection_id
                               JOIN shipment s3 ON s3.id = ins.shipment_id
                              WHERE substr(s3.accepted_at, 1, 7) =
                                    substr(s.accepted_at, 1, 7)
                                AND s3.accepted_at BETWEEN ? AND ?) AS violations
                       FROM shipment s
                      WHERE s.accepted_at BETWEEN ? AND ?
                      GROUP BY substr(s.accepted_at, 1, 7)
                      ORDER BY grp"""
            params = (date_from, date_to, date_from, date_to, date_from, date_to)
        elif group == "status":
            sql = """SELECT s.status AS grp,
                            COUNT(*) AS shipments,
                            (SELECT COUNT(*)
                               FROM dg_item i
                               JOIN shipment s2 ON s2.id = i.shipment_id
                              WHERE s2.status = s.status
                                AND s2.accepted_at BETWEEN ? AND ?) AS items,
                            COALESCE(SUM(s.total_places), 0) AS places,
                            COALESCE(SUM(s.total_weight_kg), 0) AS weight,
                            (SELECT COUNT(*)
                               FROM violation v
                               JOIN inspection ins ON ins.id = v.inspection_id
                               JOIN shipment s3 ON s3.id = ins.shipment_id
                              WHERE s3.status = s.status
                                AND s3.accepted_at BETWEEN ? AND ?) AS violations
                       FROM shipment s
                      WHERE s.accepted_at BETWEEN ? AND ?
                      GROUP BY s.status
                      ORDER BY shipments DESC"""
            params = (date_from, date_to, date_from, date_to, date_from, date_to)
        else:
            sql = """SELECT c.code || ' - ' || c.name AS grp,
                            COUNT(DISTINCT s.id) AS shipments,
                            COUNT(i.id) AS items,
                            COALESCE(SUM(i.places), 0) AS places,
                            COALESCE(SUM(i.gross_weight_kg), 0) AS weight,
                            (SELECT COUNT(DISTINCT v.id)
                               FROM violation v
                               JOIN inspection ins ON ins.id = v.inspection_id
                               JOIN dg_item i2 ON i2.shipment_id = ins.shipment_id
                               JOIN un_number u2 ON u2.id = i2.un_id
                              WHERE u2.class_id = c.id
                                AND ins.shipment_id IN
                                    (SELECT id FROM shipment
                                      WHERE accepted_at BETWEEN ? AND ?))
                                AS violations
                       FROM dg_item i
                       JOIN un_number u ON u.id = i.un_id
                       JOIN dg_class c ON c.id = u.class_id
                       JOIN shipment s ON s.id = i.shipment_id
                      WHERE s.accepted_at BETWEEN ? AND ?
                      GROUP BY c.id
                      ORDER BY weight DESC"""
            params = (date_from, date_to, date_from, date_to)
        return self.db.query(sql, params)

    def report_period_totals(self, date_from: str, date_to: str) -> dict[str, float]:
        row = self.db.query_one(
            """SELECT
                   (SELECT COUNT(*) FROM shipment
                     WHERE accepted_at BETWEEN ? AND ?) AS shipments,
                   (SELECT COUNT(*) FROM dg_item i
                      JOIN shipment s ON s.id = i.shipment_id
                     WHERE s.accepted_at BETWEEN ? AND ?) AS items,
                   (SELECT COALESCE(SUM(i.places), 0) FROM dg_item i
                      JOIN shipment s ON s.id = i.shipment_id
                     WHERE s.accepted_at BETWEEN ? AND ?) AS places,
                   (SELECT COALESCE(SUM(i.gross_weight_kg), 0) FROM dg_item i
                      JOIN shipment s ON s.id = i.shipment_id
                     WHERE s.accepted_at BETWEEN ? AND ?) AS weight,
                   (SELECT COUNT(*) FROM violation v
                      JOIN inspection ins ON ins.id = v.inspection_id
                      JOIN shipment s ON s.id = ins.shipment_id
                     WHERE s.accepted_at BETWEEN ? AND ?) AS violations""",
            (date_from, date_to) * 5)
        return dict(row) if row else {}

    def report_problems(self) -> list[dict[str, Any]]:
        rows: list[dict[str, Any]] = []
        for row in self.db.query("SELECT * FROM v_open_violations ORDER BY days_overdue DESC"):
            rows.append({
                "type": "Нарушение",
                "object": row["shipment_number"],
                "description": f"{row['check_code']}: {row['description']}",
                "due": format_date(row["due_date"]),
                "state": ("просрочено на %d дн." % row["days_overdue"]
                          if row["days_overdue"] > 0 else row["status"]),
            })
        for row in self.db.query(
                """SELECT number, accepted_at, status FROM shipment
                    WHERE status IN ('зарегистрирована', 'на проверке')
                      AND id NOT IN (SELECT shipment_id FROM inspection)
                    ORDER BY accepted_at"""):
            rows.append({
                "type": "Нет проверки",
                "object": row["number"],
                "description": "Партия не проходила проверку",
                "due": format_date(row["accepted_at"]),
                "state": row["status"],
            })
        for row in self.db.query(
                "SELECT * FROM v_training_status WHERE state <> 'действует' "
                "ORDER BY valid_until"):
            rows.append({
                "type": "Обучение",
                "object": row["full_name"],
                "description": row["program"],
                "due": format_date(row["valid_until"]),
                "state": row["state"],
            })
        return rows

    def report_totals(self, rows: Sequence[sqlite3.Row]) -> dict[str, float]:
        shipments = len({r["number"] for r in rows}) if rows and "number" in rows[0].keys() else 0
        places = sum(r["total_places"] for r in rows) if rows and "total_places" in rows[0].keys() else 0
        weight = sum(r["total_weight_kg"] for r in rows) if rows and "total_weight_kg" in rows[0].keys() else 0
        violations = sum(r["violation_count"] for r in rows) if rows and "violation_count" in rows[0].keys() else 0
        return {"shipments": shipments, "places": places, "weight": weight,
                "violations": violations}

    # --- экспорт --------------------------------------------------------
    @staticmethod
    def export_csv(path: Path | str, headers: Sequence[str],
                   rows: Iterable[Sequence[Any]]) -> None:
        with open(path, "w", encoding="utf-8-sig", newline="") as fh:
            writer = csv.writer(fh, delimiter=";")
            writer.writerow(headers)
            for row in rows:
                writer.writerow(["" if value is None else value for value in row])

    # --- изменение справочников ----------------------------------------
    def save_un_number(self, data: dict[str, Any], un_id: int | None = None) -> int:
        with self.db.transaction() as conn:
            if un_id:
                conn.execute(
                    """UPDATE un_number
                          SET un_code = ?, proper_name = ?, class_id = ?,
                              packing_group = ?, special_provisions = ?,
                              erg_code = ?, air_forbidden = ?, notes = ?
                        WHERE id = ?""",
                    (data["un_code"], data["proper_name"], data["class_id"],
                     data["packing_group"], data.get("special_provisions", ""),
                     data.get("erg_code", ""), int(data.get("air_forbidden", 0)),
                     data.get("notes", ""), un_id))
                return un_id
            cur = conn.execute(
                """INSERT INTO un_number
                   (un_code, proper_name, class_id, packing_group,
                    special_provisions, erg_code, air_forbidden, notes)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (data["un_code"], data["proper_name"], data["class_id"],
                 data["packing_group"], data.get("special_provisions", ""),
                 data.get("erg_code", ""), int(data.get("air_forbidden", 0)),
                 data.get("notes", "")))
            return int(cur.lastrowid)

    def save_location(self, data: dict[str, Any],
                      location_id: int | None = None) -> int:
        with self.db.transaction() as conn:
            if location_id:
                conn.execute(
                    """UPDATE location
                          SET code = ?, name = ?, kind = ?, temperature = ?,
                              capacity_kg = ?, allowed_classes = ?, notes = ?
                        WHERE id = ?""",
                    (data["code"], data["name"], data["kind"],
                     data["temperature"], float(data["capacity_kg"]),
                     data.get("allowed_classes", ""), data.get("notes", ""),
                     location_id))
                return location_id
            cur = conn.execute(
                """INSERT INTO location
                   (code, name, kind, temperature, capacity_kg,
                    allowed_classes, notes)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (data["code"], data["name"], data["kind"], data["temperature"],
                 float(data["capacity_kg"]), data.get("allowed_classes", ""),
                 data.get("notes", "")))
            return int(cur.lastrowid)

    def save_counterparty(self, data: dict[str, Any],
                          counterparty_id: int | None = None) -> int:
        with self.db.transaction() as conn:
            if counterparty_id:
                conn.execute(
                    """UPDATE counterparty
                          SET name = ?, kind = ?, country = ?, city = ?,
                              address = ?, contact = ?, permit_no = ?
                        WHERE id = ?""",
                    (data["name"], data["kind"], data["country"], data["city"],
                     data.get("address", ""), data.get("contact", ""),
                     data.get("permit_no", ""), counterparty_id))
                return counterparty_id
            cur = conn.execute(
                """INSERT INTO counterparty
                   (name, kind, country, city, address, contact, permit_no)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (data["name"], data["kind"], data["country"], data["city"],
                 data.get("address", ""), data.get("contact", ""),
                 data.get("permit_no", "")))
            return int(cur.lastrowid)

    def save_staff(self, data: dict[str, Any], staff_id: int | None = None) -> int:
        with self.db.transaction() as conn:
            if staff_id:
                conn.execute(
                    """UPDATE staff
                          SET full_name = ?, position = ?, department = ?,
                              dg_categories = ?, hired_at = ?, active = ?
                        WHERE id = ?""",
                    (data["full_name"], data["position"],
                     data.get("department", "Служба опасных грузов"),
                     data.get("dg_categories", ""), data["hired_at"],
                     int(data.get("active", 1)), staff_id))
                return staff_id
            cur = conn.execute(
                """INSERT INTO staff
                   (full_name, position, department, dg_categories,
                    hired_at, active)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (data["full_name"], data["position"],
                 data.get("department", "Служба опасных грузов"),
                 data.get("dg_categories", ""), data["hired_at"],
                 int(data.get("active", 1))))
            return int(cur.lastrowid)

    def save_check_item(self, data: dict[str, Any],
                        check_item_id: int | None = None) -> int:
        with self.db.transaction() as conn:
            if check_item_id:
                conn.execute(
                    """UPDATE check_item
                          SET code = ?, category = ?, text = ?, reference = ?,
                              critical = ?
                        WHERE id = ?""",
                    (data["code"], data["category"], data["text"],
                     data.get("reference", ""), int(data.get("critical", 0)),
                     check_item_id))
                return check_item_id
            cur = conn.execute(
                """INSERT INTO check_item
                   (code, category, text, reference, critical)
                   VALUES (?, ?, ?, ?, ?)""",
                (data["code"], data["category"], data["text"],
                 data.get("reference", ""), int(data.get("critical", 0))))
            return int(cur.lastrowid)
