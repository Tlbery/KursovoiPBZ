# -*- coding: utf-8 -*-
"""Страница инцидентов."""
from __future__ import annotations

import tkinter as tk
from datetime import datetime
from tkinter import ttk

from .. import config
from ..db import AppError
from ..services import DgService, format_dt, parse_dt
from . import theme, widgets
from .theme import COLORS


class IncidentsPage(tk.Frame):
    def __init__(self, parent: tk.Misc, app, service: DgService):
        super().__init__(parent, bg=COLORS["bg"])
        self.app = app
        self.service = service
        self.rows: list = []
        self.current_id: int | None = None
        self._build()
        self.refresh()

    def _build(self) -> None:
        outer = tk.Frame(self, bg=COLORS["bg"], padx=18, pady=10)
        outer.pack(fill="both", expand=True)
        outer.grid_rowconfigure(1, weight=1)
        outer.grid_columnconfigure(0, weight=1)

        filters = theme.card(outer)
        filters.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        box = tk.Frame(filters, bg=COLORS["card"], padx=14, pady=10)
        box.pack(fill="x")
        tk.Label(box, text="Поиск", bg=COLORS["card"], fg=COLORS["muted"],
                 font=(theme.FONT_FAMILY, 8, "bold")).grid(row=0, column=0,
                                                          sticky="w")
        self.search_var = tk.StringVar()
        self.search = widgets.SearchEntry(box, self.search_var,
                                          "Партия или описание", 30)
        self.search.grid(row=1, column=0, padx=(0, 10))
        self.search.bind("<Return>", lambda _e: self.refresh())
        tk.Label(box, text="Статус", bg=COLORS["card"], fg=COLORS["muted"],
                 font=(theme.FONT_FAMILY, 8, "bold")).grid(row=0, column=1,
                                                           sticky="w")
        self.status_var = tk.StringVar(value="Все статусы")
        self.status_combo = ttk.Combobox(
            box, textvariable=self.status_var, state="readonly", width=17,
            values=["Все статусы", "расследуется", "закрыт"])
        self.status_combo.grid(row=1, column=1, padx=(0, 10))
        self.status_combo.bind("<<ComboboxSelected>>", lambda _e: self.refresh())
        theme.make_button(box, "Найти", self.refresh, "primary").grid(
            row=1, column=2, padx=(0, 6))
        theme.make_button(box, "Сбросить", self.reset_filters,
                          "secondary").grid(row=1, column=3)

        content = tk.Frame(outer, bg=COLORS["bg"])
        content.grid(row=1, column=0, sticky="nsew")
        content.grid_rowconfigure(0, weight=1)
        content.grid_columnconfigure(0, weight=1)
        content.grid_columnconfigure(1, minsize=430, weight=0)

        left = theme.card(content)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        left.grid_rowconfigure(1, weight=1)
        left.grid_columnconfigure(0, weight=1)
        toolbar = tk.Frame(left, bg=COLORS["card"], padx=12, pady=8)
        toolbar.grid(row=0, column=0, sticky="ew")
        tk.Label(toolbar, text="Инциденты", bg=COLORS["card"],
                 fg=COLORS["text"],
                 font=(theme.FONT_FAMILY, 12, "bold")).pack(side="left")
        self.count_label = tk.Label(toolbar, text="", bg=COLORS["card"],
                                    fg=COLORS["muted"],
                                    font=(theme.FONT_FAMILY, 8))
        self.count_label.pack(side="left", padx=(10, 0))
        theme.make_button(toolbar, "Новый инцидент", self.new_incident,
                          "primary").pack(side="right")

        columns = [
            ("id", "№", 36, "center"),
            ("date", "Дата", 100, "center"),
            ("shipment", "Партия", 85, "w"),
            ("kind", "Тип", 260, "w"),
            ("location", "Место", 45, "w"),
            ("damage", "Ущерб, руб.", 85, "e"),
            ("status", "Статус", 85, "w"),
        ]
        self.tree_frame, self.tree = widgets.make_tree(left, columns, height=19)
        self.tree_frame.grid(row=1, column=0, sticky="nsew", padx=10,
                             pady=(0, 10))
        self.tree.bind("<<TreeviewSelect>>", self.on_select)
        self.empty = widgets.EmptyState(left, "Инциденты не найдены",
                                        "Измените условия поиска.")

        self.detail = theme.card(content)
        self.detail.grid(row=0, column=1, sticky="nsew")
        self.detail.configure(width=430)
        self.detail.pack_propagate(False)
        self._build_detail()

    def _build_detail(self) -> None:
        head = tk.Frame(self.detail, bg=COLORS["card"], padx=14, pady=10)
        head.pack(fill="x")
        self.detail_title = tk.Label(head, text="Выберите инцидент",
                                     bg=COLORS["card"], fg=COLORS["text"],
                                     font=(theme.FONT_FAMILY, 14, "bold"),
                                     anchor="w")
        self.detail_title.pack(side="left")
        self.status_pill = tk.Label(head, text="", bg=COLORS["card"],
                                    fg=COLORS["muted"],
                                    font=(theme.FONT_FAMILY, 9, "bold"))
        self.status_pill.pack(side="right")

        self.info = tk.Frame(self.detail, bg=COLORS["card"], padx=14)
        self.info.pack(fill="x")
        self.info_labels = {}
        for idx, (key, label) in enumerate([
                ("date", "Дата"), ("shipment", "Партия"),
                ("kind", "Тип"), ("location", "Место"),
                ("damage", "Ущерб"), ("injured", "Пострадавшие")]):
            lbl = widgets.labeled_value(
                self.info, label, "-", row=idx // 2, column=idx % 2,
                wraplength=190)
            self.info_labels[key] = lbl

        tk.Label(self.detail, text="Обстоятельства", bg=COLORS["card"],
                 fg=COLORS["muted"],
                 font=(theme.FONT_FAMILY, 8, "bold")).pack(anchor="w",
                                                           padx=14)
        self.description = tk.Label(self.detail, text="-", bg=COLORS["card"],
                                    fg=COLORS["text"],
                                    font=(theme.FONT_FAMILY, 10),
                                    wraplength=390, justify="left", anchor="w")
        self.description.pack(fill="x", padx=14, pady=(2, 8))
        tk.Label(self.detail, text="Последствия и принятые меры",
                 bg=COLORS["card"], fg=COLORS["muted"],
                 font=(theme.FONT_FAMILY, 8, "bold")).pack(anchor="w",
                                                           padx=14)
        self.consequences = tk.Label(self.detail, text="-", bg=COLORS["card"],
                                     fg=COLORS["text"],
                                     font=(theme.FONT_FAMILY, 9),
                                     wraplength=390, justify="left", anchor="w")
        self.consequences.pack(fill="x", padx=14, pady=(2, 8))

        actions = tk.Frame(self.detail, bg=COLORS["card"], padx=14, pady=6)
        actions.pack(fill="x")
        self.btn_close = theme.make_button(actions, "Закрыть инцидент",
                                           self.close_incident, "primary")
        self.btn_close.pack(side="left", padx=(0, 6))
        theme.make_button(actions, "Открыть партии",
                          lambda: self.app.show_page("shipments"),
                          "secondary").pack(side="left")
        self.empty_detail = widgets.EmptyState(
            self.detail, "Инцидент не выбран", "Выберите запись в списке слева.")
        self.empty_detail.show()

    # ------------------------------------------------------------------
    def refresh(self) -> None:
        status = self.status_var.get()
        if status == "Все статусы":
            status = ""
        try:
            self.rows = self.service.list_incidents(search=self.search.value(),
                                                    status=status)
        except AppError as exc:
            widgets.show_error(self, "Ошибка выборки", exc.message, exc.hint)
            return
        table = []
        for row in self.rows:
            table.append([
                str(row["id"]), format_dt(row["occurred_at"]),
                row["shipment_number"] or "-", row["kind"],
                row["location_code"] or "-", f"{row['damage_rub']:.0f}",
                row["status"],
            ])
        widgets.fill_tree(self.tree, table)
        self.count_label.configure(text=f"{len(table)} записей")
        if table:
            self.empty.hide()
            self.tree.selection_set("0")
            self.tree.see("0")
            self.on_select()
            self.update_idletasks()
        else:
            self.empty.show()
            self.clear_detail()

    def reset_filters(self) -> None:
        self.search.clear()
        self.status_var.set("Все статусы")
        self.refresh()

    def on_select(self, _event=None) -> None:
        idx = widgets.tree_selected_index(self.tree)
        if idx is None or idx >= len(self.rows):
            return
        self.current_id = self.rows[idx]["id"]
        self.load_detail(self.current_id)

    def load_detail(self, incident_id: int) -> None:
        try:
            row = self.service.get_incident(incident_id)
        except AppError as exc:
            widgets.show_error(self, "Ошибка", exc.message, exc.hint)
            return
        self.empty_detail.hide()
        self.detail_title.configure(text=f"Инцидент № {incident_id}")
        self.status_pill.configure(text=row["status"])
        self.info_labels["date"].configure(text=format_dt(row["occurred_at"]))
        self.info_labels["shipment"].configure(text=row["shipment_number"] or "-")
        self.info_labels["kind"].configure(text=row["kind"])
        self.info_labels["location"].configure(text=row["location_code"] or "-")
        self.info_labels["damage"].configure(text=f"{row['damage_rub']:.0f} руб.")
        self.info_labels["injured"].configure(text=str(row["injured"]))
        self.description.configure(text=row["description"])
        self.consequences.configure(text=row["consequences"] or "-")
        self.btn_close.configure(
            state="normal" if row["status"] == "расследуется" else "disabled")

    def clear_detail(self) -> None:
        self.current_id = None
        self.detail_title.configure(text="Выберите инцидент")
        self.status_pill.configure(text="")
        for lbl in self.info_labels.values():
            lbl.configure(text="-")
        self.description.configure(text="-")
        self.consequences.configure(text="-")
        self.btn_close.configure(state="disabled")
        self.empty_detail.show()

    def new_incident(self) -> None:
        dialog = IncidentDialog(self, self.service)
        if dialog.show_modal():
            incident_id = dialog.result_id
            self.refresh()
            self._select_incident(incident_id)
            self.app.set_status("Инцидент зарегистрирован")

    def _select_incident(self, incident_id: int | None) -> None:
        if not incident_id:
            return
        for index, row in enumerate(self.rows):
            if row["id"] == incident_id:
                self.tree.selection_set(str(index))
                self.tree.see(str(index))
                self.on_select()
                self.update_idletasks()
                return

    def close_incident(self) -> None:
        if not self.current_id:
            return
        current = self.current_id
        if not widgets.ask_confirm(
                self, "Закрыть инцидент?",
                "Инцидент будет переведён в статус «закрыт». "
                "Убедитесь, что причины установлены и меры приняты.",
                "Закрыть"):
            return
        try:
            self.service.close_incident(current)
            self.refresh()
            self._select_incident(current)
            self.app.set_status("Инцидент закрыт")
        except AppError as exc:
            widgets.show_error(self, "Не удалось закрыть", exc.message, exc.hint)


class IncidentDialog(widgets.FormDialog):
    def __init__(self, parent: tk.Misc, service: DgService):
        self.service = service
        super().__init__(parent, "Новый инцидент",
                         "Регистрация происшествия с опасным грузом",
                         width=640, height=740)
        self._build_fields()

    def _build_fields(self) -> None:
        self.shipments = self.service.list_shipments()
        self.locations = self.service.locations()
        self.shipment_combo = ttk.Combobox(
            self.body, state="readonly",
            values=["Без привязки"] + [
                f"{s['number']} - {s['shipper']}" for s in self.shipments])
        self.shipment_combo.current(0)
        self.add_field("Партия", self.shipment_combo)
        self.occurred_var = tk.StringVar(
            value=datetime.now().strftime("%d.%m.%Y %H:%M"))
        self.add_field("Дата и время (ДД.ММ.ГГГГ ЧЧ:ММ)",
                       ttk.Entry(self.body, textvariable=self.occurred_var))
        self.kind_var = tk.StringVar(value=config.INCIDENT_KINDS[0])
        self.add_field("Тип инцидента",
                       ttk.Combobox(self.body, textvariable=self.kind_var,
                                    state="readonly",
                                    values=config.INCIDENT_KINDS))
        self.location_combo = ttk.Combobox(
            self.body, state="readonly",
            values=["Не указано"] + [f"{x['code']} - {x['name']}"
                                     for x in self.locations])
        self.location_combo.current(0)
        self.add_field("Место", self.location_combo)
        self.add_label("Обстоятельства")
        self.description = widgets.make_text(self.body, height=5)
        self.add_widget(self.description)
        self.add_label("Последствия и принятые меры")
        self.consequences = widgets.make_text(self.body, height=3)
        self.add_widget(self.consequences)
        self.injured_var = tk.StringVar(value="0")
        self.add_field("Пострадавшие, чел.",
                       ttk.Entry(self.body, textvariable=self.injured_var))
        self.damage_var = tk.StringVar(value="0")
        self.add_field("Ущерб, руб.",
                       ttk.Entry(self.body, textvariable=self.damage_var))

    def on_save(self) -> None:
        try:
            injured = int(self.injured_var.get())
            damage = float(self.damage_var.get().replace(",", "."))
        except ValueError as exc:
            raise AppError("Проверьте числовые поля.") from exc
        shipment_idx = self.shipment_combo.current()
        data = {
            "shipment_id": self.shipments[shipment_idx - 1]["id"]
            if shipment_idx > 0 else None,
            "occurred_at_text": self.occurred_var.get(),
            "kind": self.kind_var.get(),
            "location_id": self.locations[self.location_combo.current() - 1]["id"]
            if self.location_combo.current() > 0 else None,
            "description": widgets.text_get(self.description),
            "consequences": widgets.text_get(self.consequences),
            "injured": injured,
            "damage_rub": damage,
        }
        self.result_id = self.service.create_incident(data)
