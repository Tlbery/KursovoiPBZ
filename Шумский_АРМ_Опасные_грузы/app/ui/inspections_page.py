# -*- coding: utf-8 -*-
"""Страница проверок партий."""
from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from .. import config
from ..db import AppError
from ..services import DgService, format_date, format_dt, parse_date
from . import theme, widgets
from .theme import COLORS


class InspectionsPage(tk.Frame):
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
                                          "Партия или инспектор", 28)
        self.search.grid(row=1, column=0, padx=(0, 10))
        self.search.bind("<Return>", lambda _e: self.refresh())

        tk.Label(box, text="Результат", bg=COLORS["card"], fg=COLORS["muted"],
                 font=(theme.FONT_FAMILY, 8, "bold")).grid(row=0, column=1,
                                                           sticky="w")
        self.result_var = tk.StringVar(value="Все результаты")
        self.result_combo = ttk.Combobox(
            box, textvariable=self.result_var, state="readonly", width=18,
            values=["Все результаты"] + config.INSPECTION_RESULTS)
        self.result_combo.grid(row=1, column=1, padx=(0, 10))
        self.result_combo.bind("<<ComboboxSelected>>", lambda _e: self.refresh())

        tk.Label(box, text="Вид", bg=COLORS["card"], fg=COLORS["muted"],
                 font=(theme.FONT_FAMILY, 8, "bold")).grid(row=0, column=2,
                                                           sticky="w")
        self.kind_var = tk.StringVar(value="Все виды")
        self.kind_combo = ttk.Combobox(
            box, textvariable=self.kind_var, state="readonly", width=16,
            values=["Все виды", "документарная", "физическая",
                    "выборочная", "повторная"])
        self.kind_combo.grid(row=1, column=2, padx=(0, 10))
        self.kind_combo.bind("<<ComboboxSelected>>", lambda _e: self.refresh())

        theme.make_button(box, "Найти", self.refresh, "primary").grid(
            row=1, column=3, padx=(0, 6))
        theme.make_button(box, "Сбросить", self.reset_filters,
                          "secondary").grid(row=1, column=4)

        content = tk.Frame(outer, bg=COLORS["bg"])
        content.grid(row=1, column=0, sticky="nsew")
        content.grid_rowconfigure(0, weight=1)
        content.grid_columnconfigure(0, weight=1)
        content.grid_columnconfigure(1, minsize=460, weight=0)

        left = theme.card(content)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        left.grid_rowconfigure(1, weight=1)
        left.grid_columnconfigure(0, weight=1)
        toolbar = tk.Frame(left, bg=COLORS["card"], padx=12, pady=8)
        toolbar.grid(row=0, column=0, sticky="ew")
        tk.Label(toolbar, text="Журнал проверок", bg=COLORS["card"],
                 fg=COLORS["text"],
                 font=(theme.FONT_FAMILY, 12, "bold")).pack(side="left")
        self.count_label = tk.Label(toolbar, text="", bg=COLORS["card"],
                                    fg=COLORS["muted"],
                                    font=(theme.FONT_FAMILY, 8))
        self.count_label.pack(side="left", padx=(10, 0))
        theme.make_button(toolbar, "Новая проверка", self.new_inspection,
                          "primary").pack(side="right")

        columns = [
            ("date", "Дата", 88, "center"),
            ("shipment", "Партия", 78, "w"),
            ("inspector", "Инспектор", 190, "w"),
            ("kind", "Вид", 105, "w"),
            ("result", "Результат", 100, "w"),
            ("failed", "Несоотв.", 62, "center"),
            ("viol", "Наруш.", 55, "center"),
        ]
        self.tree_frame, self.tree = widgets.make_tree(left, columns, height=19)
        self.tree_frame.grid(row=1, column=0, sticky="nsew", padx=10,
                             pady=(0, 10))
        self.tree.bind("<<TreeviewSelect>>", self.on_select)
        self.tree.bind("<Double-1>", lambda _e: self.continue_inspection())
        self.empty = widgets.EmptyState(left, "Проверки не найдены",
                                        "Измените условия поиска.")

        self.detail = theme.card(content)
        self.detail.grid(row=0, column=1, sticky="nsew")
        self.detail.configure(width=460)
        self.detail.pack_propagate(False)
        self._build_detail()

    def _build_detail(self) -> None:
        head = tk.Frame(self.detail, bg=COLORS["card"], padx=14, pady=10)
        head.pack(fill="x")
        self.detail_title = tk.Label(head, text="Выберите проверку",
                                     bg=COLORS["card"], fg=COLORS["text"],
                                     font=(theme.FONT_FAMILY, 14, "bold"),
                                     anchor="w")
        self.detail_title.pack(side="left")
        self.result_pill = tk.Label(head, text="", bg=COLORS["card"],
                                    fg=COLORS["muted"],
                                    font=(theme.FONT_FAMILY, 9, "bold"))
        self.result_pill.pack(side="right")

        self.info = tk.Frame(self.detail, bg=COLORS["card"], padx=14)
        self.info.pack(fill="x")
        self.info_labels = {}
        for idx, (key, label) in enumerate([
                ("shipment", "Партия"), ("inspector", "Инспектор"),
                ("kind", "Вид проверки"), ("result", "Результат"),
                ("started", "Начало"), ("finished", "Окончание")]):
            lbl = widgets.labeled_value(
                self.info, label, "-", row=idx // 2, column=idx % 2,
                wraplength=190)
            self.info_labels[key] = lbl

        actions = tk.Frame(self.detail, bg=COLORS["card"], padx=14, pady=6)
        actions.pack(fill="x")
        self.btn_continue = theme.make_button(actions, "Продолжить",
                                              self.continue_inspection,
                                              "primary")
        self.btn_continue.pack(side="left", padx=(0, 6))
        theme.make_button(actions, "Открыть партию", self.open_shipment,
                          "secondary").pack(side="left")

        self.tabs = ttk.Notebook(self.detail)
        self.tabs.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        checks_tab = tk.Frame(self.tabs, bg=COLORS["card"])
        self.tabs.add(checks_tab, text="Чек-лист")
        check_cols = [
            ("code", "Код", 42, "w"),
            ("text", "Пункт", 275, "w"),
            ("result", "Результат", 90, "w"),
        ]
        self.checks_frame, self.checks_tree = widgets.make_tree(
            checks_tab, check_cols, height=10)
        self.checks_frame.pack(fill="both", expand=True)

        viol_tab = tk.Frame(self.tabs, bg=COLORS["card"])
        self.tabs.add(viol_tab, text="Нарушения")
        viol_cols = [
            ("code", "Код", 48, "w"),
            ("severity", "Тяжесть", 95, "w"),
            ("status", "Статус", 85, "w"),
            ("due", "Срок", 80, "center"),
        ]
        self.viol_frame, self.viol_tree = widgets.make_tree(
            viol_tab, viol_cols, height=10)
        self.viol_frame.pack(fill="both", expand=True)

    # ------------------------------------------------------------------
    def refresh(self) -> None:
        result = self.result_var.get()
        if result == "Все результаты":
            result = ""
        kind = self.kind_var.get()
        if kind == "Все виды":
            kind = ""
        try:
            self.rows = self.service.list_inspections(
                search=self.search.value(), result=result, kind=kind)
        except AppError as exc:
            widgets.show_error(self, "Ошибка выборки", exc.message, exc.hint)
            return
        table = []
        for row in self.rows:
            table.append([
                format_dt(row["started_at"]), row["shipment_number"],
                row["inspector"], row["kind"], row["result"],
                str(row["checks_failed"]), str(row["violations"]),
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
        self.result_var.set("Все результаты")
        self.kind_var.set("Все виды")
        self.refresh()

    def on_select(self, _event=None) -> None:
        idx = widgets.tree_selected_index(self.tree)
        if idx is None or idx >= len(self.rows):
            return
        self.current_id = self.rows[idx]["id"]
        self.load_detail(self.current_id)

    def load_detail(self, inspection_id: int) -> None:
        try:
            row = self.service.get_inspection(inspection_id)
            checks = self.service.inspection_checks(inspection_id)
            violations = self.service.inspection_violations(inspection_id)
        except AppError as exc:
            widgets.show_error(self, "Ошибка", exc.message, exc.hint)
            return
        self.detail_title.configure(text=f"Проверка № {inspection_id}")
        self.result_pill.configure(text=row["result"])
        self.info_labels["shipment"].configure(text=row["shipment_number"])
        self.info_labels["inspector"].configure(text=row["inspector"])
        self.info_labels["kind"].configure(text=row["kind"])
        self.info_labels["result"].configure(text=row["result"])
        self.info_labels["started"].configure(text=format_dt(row["started_at"]))
        self.info_labels["finished"].configure(text=format_dt(row["finished_at"]))
        check_table = []
        for check in checks:
            check_table.append([check["code"], check["text"], check["result"]])
        widgets.fill_tree(self.checks_tree, check_table)
        viol_table = []
        for v in violations:
            viol_table.append([v["code"], v["severity"], v["status"],
                               format_date(v["due_date"])])
        widgets.fill_tree(self.viol_tree, viol_table)
        self.btn_continue.configure(
            state="normal" if row["result"] == "не завершена" else "disabled")

    def clear_detail(self) -> None:
        self.current_id = None
        self.detail_title.configure(text="Выберите проверку")
        self.result_pill.configure(text="")
        for lbl in self.info_labels.values():
            lbl.configure(text="-")
        self.checks_tree.delete(*self.checks_tree.get_children())
        self.viol_tree.delete(*self.viol_tree.get_children())
        self.btn_continue.configure(state="disabled")

    def _select_inspection(self, inspection_id: int | None) -> None:
        if not inspection_id:
            return
        for index, row in enumerate(self.rows):
            if row["id"] == inspection_id:
                self.tree.selection_set(str(index))
                self.tree.see(str(index))
                self.on_select()
                self.update_idletasks()
                return

    # ------------------------------------------------------------------
    def new_inspection(self) -> None:
        from .inspection_dialog import InspectionDialog
        shipment_id = getattr(self.app, "pending_shipment_id", None)
        if not shipment_id:
            widgets.show_info(
                self, "Выберите партию",
                "Откройте журнал партий, выберите партию и нажмите «Проверка».")
            self.app.show_page("shipments")
            return
        self.app.pending_shipment_id = None
        dialog = InspectionDialog(self, self.service, self.app,
                                  shipment_id=shipment_id)
        if dialog.show_modal():
            inspection_id = dialog.result_id
            self.refresh()
            self._select_inspection(inspection_id)
            self.app.set_status("Проверка сохранена")

    def continue_inspection(self) -> None:
        if not self.current_id:
            return
        current = self.current_id
        row = self.service.get_inspection(current)
        if row["result"] != "не завершена":
            widgets.show_info(self, "Проверка завершена",
                              "Результат завершённой проверки изменить нельзя.")
            return
        from .inspection_dialog import InspectionDialog
        dialog = InspectionDialog(self, self.service, self.app,
                                  inspection_id=current)
        if dialog.show_modal():
            self.refresh()
            self._select_inspection(current)
            self.app.set_status("Проверка завершена")

    def open_shipment(self) -> None:
        if not self.current_id:
            return
        row = self.service.get_inspection(self.current_id)
        self.app.pending_shipment_id = row["shipment_id"]
        self.app.show_page("shipments")
