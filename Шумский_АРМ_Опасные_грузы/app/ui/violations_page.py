# -*- coding: utf-8 -*-
"""Страница нарушений."""
from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from .. import config
from ..db import AppError
from ..services import DgService, format_date
from . import theme, widgets
from .theme import COLORS


class ViolationsPage(tk.Frame):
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
                                          "Партия, код или описание", 30)
        self.search.grid(row=1, column=0, padx=(0, 10))
        self.search.bind("<Return>", lambda _e: self.refresh())

        tk.Label(box, text="Статус", bg=COLORS["card"], fg=COLORS["muted"],
                 font=(theme.FONT_FAMILY, 8, "bold")).grid(row=0, column=1,
                                                           sticky="w")
        self.status_var = tk.StringVar(value="открыто")
        self.status_combo = ttk.Combobox(
            box, textvariable=self.status_var, state="readonly", width=15,
            values=["Все статусы"] + config.VIOLATION_STATUSES)
        self.status_combo.grid(row=1, column=1, padx=(0, 10))
        self.status_combo.bind("<<ComboboxSelected>>", lambda _e: self.refresh())

        tk.Label(box, text="Тяжесть", bg=COLORS["card"], fg=COLORS["muted"],
                 font=(theme.FONT_FAMILY, 8, "bold")).grid(row=0, column=2,
                                                           sticky="w")
        self.severity_var = tk.StringVar(value="Все")
        self.severity_combo = ttk.Combobox(
            box, textvariable=self.severity_var, state="readonly", width=16,
            values=["Все"] + config.VIOLATION_SEVERITIES)
        self.severity_combo.grid(row=1, column=2, padx=(0, 10))
        self.severity_combo.bind("<<ComboboxSelected>>", lambda _e: self.refresh())

        theme.make_button(box, "Найти", self.refresh, "primary").grid(
            row=1, column=3, padx=(0, 6))
        theme.make_button(box, "Сбросить", self.reset_filters,
                          "secondary").grid(row=1, column=4)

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
        tk.Label(toolbar, text="Нарушения", bg=COLORS["card"],
                 fg=COLORS["text"],
                 font=(theme.FONT_FAMILY, 12, "bold")).pack(side="left")
        self.count_label = tk.Label(toolbar, text="", bg=COLORS["card"],
                                    fg=COLORS["muted"],
                                    font=(theme.FONT_FAMILY, 8))
        self.count_label.pack(side="left", padx=(10, 0))

        columns = [
            ("id", "№", 32, "center"),
            ("shipment", "Партия", 78, "w"),
            ("code", "Код", 38, "w"),
            ("description", "Описание", 250, "w"),
            ("severity", "Тяжесть", 82, "w"),
            ("due", "Срок", 68, "center"),
            ("overdue", "Просрочка", 60, "center"),
            ("status", "Статус", 72, "w"),
        ]
        self.tree_frame, self.tree = widgets.make_tree(left, columns, height=19)
        self.tree_frame.grid(row=1, column=0, sticky="nsew", padx=10,
                             pady=(0, 10))
        self.tree.bind("<<TreeviewSelect>>", self.on_select)
        self.empty = widgets.EmptyState(left, "Нарушения не найдены",
                                        "Измените условия поиска.")

        self.detail = theme.card(content)
        self.detail.grid(row=0, column=1, sticky="nsew")
        self.detail.configure(width=430)
        self.detail.pack_propagate(False)
        self._build_detail()

    def _build_detail(self) -> None:
        head = tk.Frame(self.detail, bg=COLORS["card"], padx=14, pady=10)
        head.pack(fill="x")
        self.detail_title = tk.Label(head, text="Выберите нарушение",
                                     bg=COLORS["card"], fg=COLORS["text"],
                                     font=(theme.FONT_FAMILY, 14, "bold"),
                                     anchor="w")
        self.detail_title.pack(side="left")
        self.severity_pill = tk.Label(head, text="", bg=COLORS["card"],
                                      fg=COLORS["danger"],
                                      font=(theme.FONT_FAMILY, 9, "bold"))
        self.severity_pill.pack(side="right")

        self.info = tk.Frame(self.detail, bg=COLORS["card"], padx=14)
        self.info.pack(fill="x")
        self.info_labels = {}
        for idx, (key, label) in enumerate([
                ("shipment", "Партия"), ("inspector", "Инспектор"),
                ("code", "Пункт"), ("status", "Статус"),
                ("due", "Срок устранения"), ("overdue", "Просрочка")]):
            lbl = widgets.labeled_value(
                self.info, label, "-", row=idx // 2, column=idx % 2,
                wraplength=190)
            self.info_labels[key] = lbl

        tk.Label(self.detail, text="Описание", bg=COLORS["card"],
                 fg=COLORS["muted"],
                 font=(theme.FONT_FAMILY, 8, "bold")).pack(anchor="w",
                                                           padx=14)
        self.description = tk.Label(self.detail, text="-", bg=COLORS["card"],
                                    fg=COLORS["text"],
                                    font=(theme.FONT_FAMILY, 10),
                                    wraplength=390, justify="left", anchor="w")
        self.description.pack(fill="x", padx=14, pady=(2, 8))

        tk.Label(self.detail, text="Требование", bg=COLORS["card"],
                 fg=COLORS["muted"],
                 font=(theme.FONT_FAMILY, 8, "bold")).pack(anchor="w",
                                                           padx=14)
        self.requirement = tk.Label(self.detail, text="-", bg=COLORS["card"],
                                    fg=COLORS["text"],
                                    font=(theme.FONT_FAMILY, 9),
                                    wraplength=390, justify="left", anchor="w")
        self.requirement.pack(fill="x", padx=14, pady=(2, 8))

        self.resolve_frame = tk.Frame(self.detail, bg=COLORS["card"], padx=14)
        self.resolve_frame.pack(fill="x")
        tk.Label(self.resolve_frame, text="Меры устранения", bg=COLORS["card"],
                 fg=COLORS["muted"],
                 font=(theme.FONT_FAMILY, 8, "bold")).pack(anchor="w")
        self.resolution = tk.Label(self.resolve_frame, text="-",
                                   bg=COLORS["card"], fg=COLORS["success"],
                                   font=(theme.FONT_FAMILY, 9),
                                   wraplength=390, justify="left", anchor="w")
        self.resolution.pack(fill="x", pady=(2, 8))

        actions = tk.Frame(self.detail, bg=COLORS["card"], padx=14, pady=6)
        actions.pack(fill="x")
        self.btn_resolve = theme.make_button(actions, "Устранить",
                                             self.resolve, "primary")
        self.btn_resolve.pack(side="left", padx=(0, 6))
        theme.make_button(actions, "Открыть проверки",
                          lambda: self.app.show_page("inspections"),
                          "secondary").pack(side="left")
        self.empty_detail = widgets.EmptyState(
            self.detail, "Нарушение не выбрано",
            "Выберите запись в списке слева.")
        self.empty_detail.show()

    # ------------------------------------------------------------------
    def refresh(self) -> None:
        status = self.status_var.get()
        if status == "Все статусы":
            status = ""
        severity = self.severity_var.get()
        if severity == "Все":
            severity = ""
        try:
            self.rows = self.service.list_violations(
                status=status, severity=severity, search=self.search.value())
        except AppError as exc:
            widgets.show_error(self, "Ошибка выборки", exc.message, exc.hint)
            return
        table = []
        for row in self.rows:
            overdue = row["days_overdue"] if "days_overdue" in row.keys() else 0
            table.append([
                str(row["id"]), row["shipment_number"], row["check_code"],
                row["description"], row["severity"], format_date(row["due_date"]),
                f"{overdue} дн." if overdue and overdue > 0 else "-",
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
        self.severity_var.set("Все")
        self.refresh()

    def on_select(self, _event=None) -> None:
        idx = widgets.tree_selected_index(self.tree)
        if idx is None or idx >= len(self.rows):
            return
        self.current_id = self.rows[idx]["id"]
        self.load_detail(self.current_id)

    def load_detail(self, violation_id: int) -> None:
        try:
            row = self.service.get_violation(violation_id)
        except AppError as exc:
            widgets.show_error(self, "Ошибка", exc.message, exc.hint)
            return
        self.empty_detail.hide()
        self.detail_title.configure(text=f"Нарушение № {violation_id}")
        self.severity_pill.configure(text=row["severity"])
        self.info_labels["shipment"].configure(text=row["shipment_number"])
        self.info_labels["inspector"].configure(text=row["inspector"])
        self.info_labels["code"].configure(text=row["check_code"])
        self.info_labels["status"].configure(text=row["status"])
        self.info_labels["due"].configure(text=format_date(row["due_date"]))
        overdue = 0
        try:
            overdue = int(self.service.db.scalar(
                "SELECT CAST(julianday('now') - julianday(?) AS INTEGER)",
                (row["due_date"],), 0) or 0)
        except Exception:
            overdue = 0
        self.info_labels["overdue"].configure(
            text=f"{overdue} дн." if overdue > 0 else "-",
            fg=COLORS["danger"] if overdue > 0 else COLORS["text"])
        self.description.configure(text=row["description"])
        self.requirement.configure(text=row["check_text"])
        self.resolution.configure(text=row["resolution"] or "-")
        self.btn_resolve.configure(
            state="normal" if row["status"] in ("открыто", "просрочено")
            else "disabled")

    def clear_detail(self) -> None:
        self.current_id = None
        self.detail_title.configure(text="Выберите нарушение")
        self.severity_pill.configure(text="")
        for lbl in self.info_labels.values():
            lbl.configure(text="-")
        self.description.configure(text="-")
        self.requirement.configure(text="-")
        self.resolution.configure(text="-")
        self.btn_resolve.configure(state="disabled")
        self.empty_detail.show()

    def resolve(self) -> None:
        if not self.current_id:
            return
        try:
            row = self.service.get_violation(self.current_id)
        except AppError as exc:
            widgets.show_error(self, "Ошибка", exc.message, exc.hint)
            return
        dialog = ResolveDialog(self, row["description"])
        result = dialog.show_modal()
        if result:
            try:
                self.service.resolve_violation(self.current_id, result)
                current = self.current_id
                self.refresh()
                for index, row in enumerate(self.rows):
                    if row["id"] == current:
                        self.tree.selection_set(str(index))
                        self.tree.see(str(index))
                        self.on_select()
                        break
                self.update_idletasks()
                self.app.set_status("Нарушение устранено")
            except AppError as exc:
                widgets.show_error(self, "Не удалось сохранить",
                                   exc.message, exc.hint)


class ResolveDialog(widgets.FormDialog):
    def __init__(self, parent: tk.Misc, description: str):
        super().__init__(parent, "Устранение нарушения",
                         description[:120], width=580, height=380)
        self.add_label("Какие меры приняты")
        self.text = widgets.make_text(self.body, height=6)
        self.add_widget(self.text)

    def on_save(self) -> None:
        text = widgets.text_get(self.text)
        if not text:
            raise AppError("Опишите принятые меры.")
        self.result = text
