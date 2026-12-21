# -*- coding: utf-8 -*-
"""Диалог проверки партии по чек-листу."""
from __future__ import annotations

import tkinter as tk
from datetime import datetime
from tkinter import ttk

from ..db import AppError
from ..services import DgService, format_dt, parse_dt
from . import theme, widgets
from .theme import COLORS


class InspectionDialog(widgets.FormDialog):
    def __init__(self, parent: tk.Misc, service: DgService, app,
                 shipment_id: int | None = None, inspection_id: int | None = None):
        self.service = service
        self.app = app
        self.shipment_id = shipment_id
        self.inspection_id = inspection_id
        self.shipment = service.get_shipment(shipment_id) if shipment_id else None
        self.inspection = (service.get_inspection(inspection_id)
                           if inspection_id else None)
        if self.inspection:
            self.shipment_id = self.inspection["shipment_id"]
            self.shipment = service.get_shipment(self.shipment_id)
        super().__init__(parent, "Новая проверка" if not inspection_id
                         else "Завершение проверки",
                         f"Партия {self.shipment['number']} - "
                         f"{self.shipment['shipper']}",
                         width=980, height=820, scrollable=False)
        self._build_fields()

    def _build_fields(self) -> None:
        top = tk.Frame(self.body, bg="#FFFFFF")
        top.pack(fill="x")
        top.grid_columnconfigure(1, weight=1)
        top.grid_columnconfigure(3, weight=1)

        tk.Label(top, text="Инспектор", bg="#FFFFFF", fg=COLORS["muted"],
                 font=(theme.FONT_FAMILY, 8, "bold")).grid(row=0, column=0,
                                                          sticky="w")
        self.staff = self.service.staff(active_only=True)
        self.inspector_combo = ttk.Combobox(
            top, state="readonly", values=[s["full_name"] for s in self.staff])
        self.inspector_combo.grid(row=1, column=0, columnspan=2, sticky="ew",
                                  padx=(0, 16))
        if self.inspection:
            for i, s in enumerate(self.staff):
                if s["full_name"] == self.inspection["inspector"]:
                    self.inspector_combo.current(i)
                    break
        elif self.staff:
            self.inspector_combo.current(0)

        tk.Label(top, text="Вид проверки", bg="#FFFFFF", fg=COLORS["muted"],
                 font=(theme.FONT_FAMILY, 8, "bold")).grid(row=0, column=2,
                                                          sticky="w")
        self.kind_var = tk.StringVar(
            value=self.inspection["kind"] if self.inspection else "физическая")
        self.kind_combo = ttk.Combobox(
            top, textvariable=self.kind_var, state="readonly",
            values=["документарная", "физическая", "выборочная", "повторная"])
        self.kind_combo.grid(row=1, column=2, columnspan=2, sticky="ew")

        tk.Label(top, text="Дата и время начала", bg="#FFFFFF",
                 fg=COLORS["muted"],
                 font=(theme.FONT_FAMILY, 8, "bold")).grid(row=2, column=0,
                                                          sticky="w",
                                                          pady=(10, 0))
        self.started_var = tk.StringVar(
            value=format_dt(self.inspection["started_at"]) if self.inspection
            else datetime.now().strftime("%d.%m.%Y %H:%M"))
        ttk.Entry(top, textvariable=self.started_var).grid(
            row=3, column=0, columnspan=2, sticky="ew", padx=(0, 16))

        tk.Label(top, text="Примечание к проверке", bg="#FFFFFF",
                 fg=COLORS["muted"],
                 font=(theme.FONT_FAMILY, 8, "bold")).grid(row=2, column=2,
                                                          sticky="w",
                                                          pady=(10, 0))
        self.notes_var = tk.StringVar(
            value=self.inspection["notes"] if self.inspection else "")
        ttk.Entry(top, textvariable=self.notes_var).grid(
            row=3, column=2, columnspan=2, sticky="ew")

        tk.Frame(self.body, bg=COLORS["border"], height=1).pack(
            fill="x", pady=(12, 8))
        tk.Label(self.body, text="Чек-лист проверки", bg="#FFFFFF",
                 fg=COLORS["text"],
                 font=(theme.FONT_FAMILY, 11, "bold")).pack(anchor="w")
        tk.Label(self.body, text="Отметьте результат по каждому пункту. "
                                "При несоответствии автоматически создаётся нарушение.",
                 bg="#FFFFFF", fg=COLORS["muted"],
                 font=(theme.FONT_FAMILY, 8)).pack(anchor="w", pady=(2, 6))

        scroll = widgets.ScrollFrame(self.body, "#FFFFFF")
        scroll.pack(fill="both", expand=True)
        self.checks = {}
        existing = {}
        if self.inspection:
            for row in self.service.inspection_checks(self.inspection_id):
                existing[row["check_item_id"]] = row
        for idx, item in enumerate(self.service.check_items()):
            row = existing.get(item["id"])
            self._add_check_row(scroll.inner, idx, item, row)

    def _add_check_row(self, parent: tk.Frame, idx: int, item,
                       existing) -> None:
        bg = "#F7FAFC" if idx % 2 else "#FFFFFF"
        row = tk.Frame(parent, bg=bg, padx=8, pady=6)
        row.pack(fill="x")
        row.grid_columnconfigure(1, minsize=500)
        row.grid_columnconfigure(2, minsize=178)
        row.grid_columnconfigure(3, weight=1)
        critical = " !" if item["critical"] else ""
        tk.Label(row, text=item["code"], bg=bg, fg=COLORS["accent"],
                 font=(theme.FONT_FAMILY, 9, "bold"), width=5,
                 anchor="w").grid(row=0, column=0, sticky="nw")
        tk.Label(row, text=item["text"] + critical, bg=bg, fg=COLORS["text"],
                 font=(theme.FONT_FAMILY, 9), wraplength=480,
                 justify="left", anchor="w").grid(row=0, column=1, sticky="w",
                                                  padx=(0, 10))
        result_var = tk.StringVar(
            value=existing["result"] if existing else "соответствует")
        result_combo = ttk.Combobox(
            row, textvariable=result_var, state="readonly", width=17,
            values=["соответствует", "не соответствует", "не применимо"])
        result_combo.grid(row=0, column=2, sticky="w", padx=(0, 10))
        comment_var = tk.StringVar(value=existing["comment"] if existing else "")
        comment = ttk.Entry(row, textvariable=comment_var)
        comment.grid(row=0, column=3, sticky="ew")
        self.checks[item["id"]] = (result_var, comment_var)

    def on_save(self) -> None:
        if self.inspector_combo.current() < 0:
            raise AppError("Выберите инспектора.")
        try:
            started = parse_dt(self.started_var.get(), "дата проверки")
        except AppError:
            raise
        if self.inspection_id is None:
            self.inspection_id = self.service.create_inspection(
                self.shipment_id,
                self.staff[self.inspector_combo.current()]["id"],
                self.kind_var.get(), started, self.notes_var.get())
        results = {item_id: (var.get(), comment.get())
                   for item_id, (var, comment) in self.checks.items()}
        result = self.service.finish_inspection(
            self.inspection_id, results, self.notes_var.get())
        self.app.set_status(f"Проверка завершена: {result}")
        self.result_id = self.inspection_id
