# -*- coding: utf-8 -*-
"""Форма грузового места."""
from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from ..db import AppError
from ..services import DgService
from . import widgets


class ItemDialog(widgets.FormDialog):
    def __init__(self, parent: tk.Misc, service: DgService, app,
                 shipment_id: int, item=None):
        self.service = service
        self.app = app
        self.shipment_id = shipment_id
        self.item = item
        super().__init__(parent, "Грузовое место" if item is None
                         else "Изменение грузового места",
                         "Опасный груз в составе партии",
                         width=600, height=760)
        self._build_fields()

    def _build_fields(self) -> None:
        item = self.item
        self.uns = self.service.un_numbers()
        self.locations = self.service.locations()
        self.un_combo = ttk.Combobox(
            self.body, state="readonly",
            values=[f"{u['un_code']} - {u['proper_name']} "
                    f"(класс {u['class_code']})" for u in self.uns])
        self.add_field("Номер ООН и наименование", self.un_combo)
        if item:
            for i, u in enumerate(self.uns):
                if u["un_code"] == item["un_code"]:
                    self.un_combo.current(i)
                    break
        elif self.uns:
            self.un_combo.current(0)

        self.places_var = tk.StringVar(value=str(item["places"]) if item else "1")
        self.add_field("Количество мест",
                       ttk.Entry(self.body, textvariable=self.places_var))
        self.gross_var = tk.StringVar(
            value=f"{item['gross_weight_kg']:.1f}" if item else "")
        self.add_field("Масса брутто, кг",
                       ttk.Entry(self.body, textvariable=self.gross_var))
        self.net_var = tk.StringVar(
            value=f"{item['net_weight_kg']:.1f}" if item else "")
        self.add_field("Масса нетто, кг",
                       ttk.Entry(self.body, textvariable=self.net_var))
        self.packing_var = tk.StringVar(
            value=item["packing_type"] if item else "картонная коробка")
        self.add_field("Тип упаковки", ttk.Entry(self.body,
                                                 textvariable=self.packing_var))
        self.pg_var = tk.StringVar(value=item["packing_group"] if item else "")
        self.pg_combo = ttk.Combobox(
            self.body, textvariable=self.pg_var, state="readonly",
            values=["I", "II", "III", "-"])
        self.add_field("Группа упаковки", self.pg_combo)

        checks = tk.Frame(self.body, bg="#FFFFFF")
        self.marking_var = tk.BooleanVar(value=bool(item["marking_ok"]) if item else True)
        self.labels_var = tk.BooleanVar(value=bool(item["labels_ok"]) if item else True)
        ttk.Checkbutton(checks, text="Маркировка нанесена",
                        variable=self.marking_var).pack(side="left", padx=(0, 20))
        ttk.Checkbutton(checks, text="Знаки опасности нанесены",
                        variable=self.labels_var).pack(side="left")
        self.add_widget(checks)

        self.location_combo = ttk.Combobox(
            self.body, state="readonly",
            values=[f"{x['code']} - {x['name']}" for x in self.locations])
        if item and item["location_code"]:
            for i, loc in enumerate(self.locations):
                if loc["code"] == item["location_code"]:
                    self.location_combo.current(i)
                    break
        elif self.locations:
            self.location_combo.current(0)
        self.add_field("Место хранения", self.location_combo)
        self.card_var = tk.StringVar(value=item["emergency_card"] if item else "")
        self.add_field("Аварийная карта",
                       ttk.Entry(self.body, textvariable=self.card_var))
        notes_value = ""
        if item is not None and "notes" in item.keys():
            notes_value = item["notes"] or ""
        self.notes_var = tk.StringVar(value=notes_value)
        self.add_field("Примечание", ttk.Entry(self.body, textvariable=self.notes_var))

    def on_save(self) -> None:
        if self.un_combo.current() < 0:
            raise AppError("Выберите номер ООН.")
        try:
            places = int(self.places_var.get())
            gross = float(self.gross_var.get().replace(",", "."))
            net = float(self.net_var.get().replace(",", "."))
        except ValueError as exc:
            raise AppError("Проверьте количество мест и массу.",
                           "Используйте целые числа и десятичную точку.") from exc
        data = {
            "un_id": self.uns[self.un_combo.current()]["id"],
            "places": places,
            "gross_weight_kg": gross,
            "net_weight_kg": net,
            "packing_type": self.packing_var.get().strip(),
            "packing_group": self.pg_var.get() or "-",
            "marking_ok": 1 if self.marking_var.get() else 0,
            "labels_ok": 1 if self.labels_var.get() else 0,
            "emergency_card": self.card_var.get().strip(),
            "location_id": self.locations[self.location_combo.current()]["id"]
            if self.location_combo.current() >= 0 else None,
            "notes": self.notes_var.get(),
        }
        if self.item:
            self.service.update_item(self.item["id"], data)
            self.result_id = self.item["id"]
        else:
            self.result_id = self.service.add_item(self.shipment_id, data)
