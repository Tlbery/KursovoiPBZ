# -*- coding: utf-8 -*-
"""Автоматизированные тесты АРМ инспектора по опасным грузам."""
from __future__ import annotations

import csv
import logging
import sqlite3
import tempfile
import unittest
import uuid
from pathlib import Path

from app import config
from app.db import AppError, Database
from app.services import DgService

logging.disable(logging.CRITICAL)
DEMO_DB = config.DB_PATH


class DgTestCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.tmpdir = Path(tempfile.mkdtemp(prefix="dg_tests_"))

    def setUp(self) -> None:
        self.path = self.tmpdir / f"test_{uuid.uuid4().hex}.db"
        src = sqlite3.connect(DEMO_DB)
        dst = sqlite3.connect(self.path)
        try:
            src.backup(dst)
        finally:
            src.close()
            dst.close()
        self.db = Database(self.path)
        self.db.connect()
        self.svc = DgService(self.db)

    def tearDown(self) -> None:
        self.db.close()
        for suffix in ("", "-wal", "-shm"):
            p = Path(str(self.path) + suffix)
            if p.exists():
                p.unlink()

    def new_shipment(self, accepted="13.12.2026") -> int:
        shippers = self.svc.counterparties("отправитель")
        consignees = self.svc.counterparties("получатель")
        carriers = self.svc.counterparties("перевозчик")
        locations = self.svc.locations()
        return self.svc.create_shipment({
            "number": "", "awb_no": "", "accepted_at_text": accepted,
            "flight_no": "B2 999", "destination": "Москва",
            "shipper_id": shippers[0]["id"],
            "consignee_id": consignees[0]["id"],
            "carrier_id": carriers[0]["id"],
            "location_id": locations[0]["id"], "notes": "Тест",
        })

    def add_item(self, shipment_id: int, un_id: int = 1) -> int:
        locations = self.svc.locations()
        return self.svc.add_item(shipment_id, {
            "un_id": un_id, "places": 2, "gross_weight_kg": 50.0,
            "net_weight_kg": 40.0, "packing_type": "коробка",
            "packing_group": "II", "marking_ok": 1, "labels_ok": 1,
            "emergency_card": "АК-1", "location_id": locations[0]["id"],
            "notes": "",
        })

    def complete_inspection(self, shipment_id: int, critical: bool = False) -> int:
        self.svc.set_shipment_status(shipment_id, "на проверке")
        inspection_id = self.svc.create_inspection(
            shipment_id, 1, "физическая", "2026-12-13 10:00")
        checks = {c["id"]: ("соответствует", "") for c in self.svc.check_items()}
        if critical:
            item = [c for c in self.svc.check_items() if c["critical"]][0]
            checks[item["id"]] = ("не соответствует", "Нет подписи")
        self.svc.finish_inspection(inspection_id, checks, "Тест")
        return inspection_id


class SchemaTests(DgTestCase):
    def test_01_schema_counts(self) -> None:
        self.assertEqual(self.db.scalar("SELECT COUNT(*) FROM dg_class"), 15)
        self.assertEqual(self.db.scalar("SELECT COUNT(*) FROM un_number"), 44)
        self.assertEqual(self.db.scalar("SELECT COUNT(*) FROM shipment"), 30)
        self.assertEqual(self.db.scalar("SELECT COUNT(*) FROM dg_item"), 60)
        self.assertEqual(self.db.scalar("SELECT COUNT(*) FROM inspection"), 28)

    def test_02_foreign_keys_enabled(self) -> None:
        self.assertEqual(self.db.scalar("PRAGMA foreign_keys"), 1)

    def test_03_view_shipment_summary(self) -> None:
        row = self.db.query_one(
            "SELECT * FROM v_shipment_summary WHERE number = 'ПГ-2026-027'")
        self.assertIsNotNone(row)
        self.assertEqual(row["status"], "отклонена")
        self.assertGreaterEqual(row["violation_count"], 1)
        self.assertEqual(row["max_class_code"], "9")

    def test_04_view_item_details(self) -> None:
        row = self.db.query_one("SELECT * FROM v_item_details LIMIT 1")
        self.assertIsNotNone(row)
        self.assertTrue(row["un_code"].startswith("UN"))
        self.assertIn(row["class_code"], [r["code"] for r in self.svc.classes()])

    def test_05_view_open_violations(self) -> None:
        rows = self.db.query("SELECT * FROM v_open_violations")
        self.assertGreater(len(rows), 0)
        self.assertTrue(all(row["status"] in ("открыто", "просрочено")
                            for row in rows))

    def test_06_view_training_status(self) -> None:
        rows = self.db.query("SELECT * FROM v_training_status")
        self.assertGreater(len(rows), 0)
        self.assertTrue(all(row["state"] in ("действует", "истекает",
                                             "просрочено") for row in rows))


class TriggerTests(DgTestCase):
    def test_07_history_insert_trigger(self) -> None:
        shipment_id = self.new_shipment()
        history = self.svc.shipment_history(shipment_id)
        self.assertEqual(len(history), 1)
        self.assertEqual(history[0]["new_status"], "зарегистрирована")

    def test_08_history_update_trigger(self) -> None:
        shipment_id = self.new_shipment()
        self.svc.set_shipment_status(shipment_id, "на проверке", "Проверка")
        history = self.svc.shipment_history(shipment_id)
        self.assertEqual(len(history), 2)
        self.assertEqual(history[-1]["old_status"], "зарегистрирована")
        self.assertEqual(history[-1]["new_status"], "на проверке")

    def test_09_status_transition_allowed(self) -> None:
        shipment_id = self.new_shipment()
        self.svc.set_shipment_status(shipment_id, "на проверке")
        self.svc.set_shipment_status(shipment_id, "допущена")
        self.assertEqual(self.svc.get_shipment(shipment_id)["status"], "допущена")

    def test_10_status_transition_blocked(self) -> None:
        shipment_id = self.new_shipment()
        with self.assertRaises(AppError):
            self.svc.set_shipment_status(shipment_id, "закрыта")
        self.assertEqual(self.svc.get_shipment(shipment_id)["status"],
                         "зарегистрирована")

    def test_11_delete_guard(self) -> None:
        shipment_id = self.new_shipment()
        self.add_item(shipment_id)
        self.complete_inspection(shipment_id)
        with self.assertRaises(AppError):
            self.svc.delete_shipment(shipment_id)
        self.assertTrue(self.svc.get_shipment(shipment_id))

    def test_12_check_violation_trigger(self) -> None:
        shipment_id = self.new_shipment()
        self.add_item(shipment_id)
        inspection_id = self.complete_inspection(shipment_id, critical=True)
        violations = self.svc.inspection_violations(inspection_id)
        self.assertEqual(len(violations), 1)
        self.assertEqual(violations[0]["severity"], "критическое")

    def test_13_inspection_result_guard(self) -> None:
        shipment_id = self.new_shipment()
        self.add_item(shipment_id)
        inspection_id = self.complete_inspection(shipment_id)
        with self.assertRaises(AppError):
            self.db.execute(
                "UPDATE inspection SET result = 'не соответствует' WHERE id = ?",
                (inspection_id,))
            self.db.connection.commit()


class ServiceTests(DgTestCase):
    def test_14_create_shipment(self) -> None:
        shipment_id = self.new_shipment()
        row = self.svc.get_shipment(shipment_id)
        self.assertEqual(row["status"], "зарегистрирована")
        self.assertTrue(row["number"].startswith("ПГ-2026-"))
        declaration = self.db.query_one(
            "SELECT * FROM declaration WHERE shipment_id = ?", (shipment_id,))
        self.assertIsNotNone(declaration)
        self.assertEqual(declaration["status"], "не проверена")

    def test_15_add_item_totals(self) -> None:
        shipment_id = self.new_shipment()
        self.add_item(shipment_id)
        row = self.svc.get_shipment(shipment_id)
        self.assertEqual(row["total_places"], 2)
        self.assertAlmostEqual(row["total_weight_kg"], 50.0)
        self.assertEqual(row["item_count"], 1)

    def test_16_item_packing_group_validation(self) -> None:
        shipment_id = self.new_shipment()
        with self.assertRaises(AppError):
            self.svc.add_item(shipment_id, {
                "un_id": 1, "places": 1, "gross_weight_kg": 10,
                "net_weight_kg": 9, "packing_type": "коробка",
                "packing_group": "III", "marking_ok": 0, "labels_ok": 0,
                "emergency_card": "", "location_id": None, "notes": "",
            })

    def test_17_item_weight_validation(self) -> None:
        shipment_id = self.new_shipment()
        with self.assertRaises(AppError):
            self.svc.add_item(shipment_id, {
                "un_id": 1, "places": 1, "gross_weight_kg": 10,
                "net_weight_kg": 12, "packing_type": "коробка",
                "packing_group": "II", "marking_ok": 0, "labels_ok": 0,
                "emergency_card": "", "location_id": None, "notes": "",
            })

    def test_18_inspection_accept(self) -> None:
        shipment_id = self.new_shipment()
        self.add_item(shipment_id)
        self.complete_inspection(shipment_id)
        self.assertEqual(self.svc.get_shipment(shipment_id)["status"], "допущена")

    def test_19_inspection_reject(self) -> None:
        shipment_id = self.new_shipment()
        self.add_item(shipment_id)
        self.complete_inspection(shipment_id, critical=True)
        self.assertEqual(self.svc.get_shipment(shipment_id)["status"], "отклонена")

    def test_20_resolve_violation(self) -> None:
        shipment_id = self.new_shipment()
        self.add_item(shipment_id)
        inspection_id = self.complete_inspection(shipment_id, critical=True)
        violation = self.svc.inspection_violations(inspection_id)[0]
        self.svc.resolve_violation(violation["id"], "Подпись получена")
        self.assertEqual(self.svc.get_violation(violation["id"])["status"],
                         "устранено")

    def test_21_incident_create_close(self) -> None:
        shipment_id = self.new_shipment()
        incident_id = self.svc.create_incident({
            "shipment_id": shipment_id, "occurred_at_text": "13.12.2026 12:00",
            "kind": "утечка", "location_id": None,
            "description": "Тестовая утечка", "consequences": "Устранено",
            "injured": 0, "damage_rub": 100,
        })
        self.assertEqual(self.svc.get_incident(incident_id)["status"],
                         "расследуется")
        self.svc.close_incident(incident_id, "Закрыто")
        self.assertEqual(self.svc.get_incident(incident_id)["status"], "закрыт")

    def test_22_search_filter(self) -> None:
        rows = self.svc.list_shipments(search="ПГ-2026-027")
        self.assertEqual(len(rows), 1)
        rows = self.svc.list_shipments(status="отклонена")
        self.assertGreaterEqual(len(rows), 2)
        rows = self.svc.list_shipments(class_code="9")
        self.assertGreater(len(rows), 0)

    def test_23_report_operational(self) -> None:
        rows = self.svc.report_operational("2026-01-01", "2026-12-31")
        self.assertEqual(len(rows), 30)
        totals = self.svc.report_totals(rows)
        self.assertEqual(totals["shipments"], 30)

    def test_24_report_summary(self) -> None:
        for group in ("class", "month", "status"):
            rows = self.svc.report_summary("2026-01-01", "2026-12-31", group)
            self.assertGreater(len(rows), 0)
        totals = self.svc.report_period_totals("2026-01-01", "2026-12-31")
        self.assertEqual(totals["shipments"], 30)

    def test_25_report_problems(self) -> None:
        rows = self.svc.report_problems()
        self.assertGreater(len(rows), 0)
        self.assertTrue(any(row["type"] == "Нарушение" for row in rows))

    def test_26_export_csv(self) -> None:
        path = self.tmpdir / "report.csv"
        self.svc.export_csv(path, ["A", "B"], [[1, "тест"], [2, None]])
        with open(path, encoding="utf-8-sig", newline="") as fh:
            rows = list(csv.reader(fh, delimiter=";"))
        self.assertEqual(rows[0], ["A", "B"])
        self.assertEqual(rows[1], ["1", "тест"])

    def test_27_reference_crud(self) -> None:
        un_id = self.svc.save_un_number({
            "un_code": "UN9998", "proper_name": "Тестовое вещество",
            "class_id": 5, "packing_group": "II", "special_provisions": "",
            "erg_code": "", "air_forbidden": 0, "notes": "",
        })
        self.assertGreater(un_id, 0)
        row = self.db.query_one("SELECT * FROM un_number WHERE id = ?", (un_id,))
        self.assertEqual(row["un_code"], "UN9998")
        loc_id = self.svc.save_location({
            "code": "T1", "name": "Тестовый склад", "kind": "склад",
            "temperature": "обычный", "capacity_kg": 100,
            "allowed_classes": "3",
        })
        self.assertGreater(loc_id, 0)

    def test_28_unique_constraint(self) -> None:
        shipment_id = self.new_shipment()
        row = self.svc.get_shipment(shipment_id)
        with self.assertRaises(AppError):
            self.db.execute(
                "INSERT INTO shipment (number, awb_no, accepted_at, flight_no, "
                "destination, shipper_id, consignee_id, carrier_id, status, "
                "created_at, updated_at) VALUES (?, ?, '2026-12-13', 'B2 1', "
                "'Москва', 1, 7, 11, 'зарегистрирована', '2026-12-13', "
                "'2026-12-13')", (row["number"], "123-99999999"))
            self.db.connection.commit()

    def test_29_dashboard(self) -> None:
        data = self.svc.dashboard()
        self.assertEqual(data["shipments"], 30)
        self.assertGreaterEqual(data["violations"], 1)
        self.assertGreaterEqual(data["items"], 60)

    def test_30_declaration_created(self) -> None:
        shipment_id = self.new_shipment()
        row = self.db.query_one(
            "SELECT * FROM declaration WHERE shipment_id = ?", (shipment_id,))
        self.assertIsNotNone(row)
        self.assertTrue(row["number"].startswith("ДГ-2026-"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
