# -*- coding: utf-8 -*-
"""Страница журнала партий опасных грузов."""
from __future__ import annotations

import tkinter as tk
from datetime import date
from tkinter import ttk

from .. import config
from ..db import AppError
from ..services import (DgService, format_date, format_dt, parse_date)
from . import theme, widgets
from .theme import COLORS


class ShipmentsPage(tk.Frame):
    def __init__(self, parent: tk.Misc, app, service: DgService):
        super().__init__(parent, bg=COLORS["bg"])
        self.app = app
        self.service = service
        self.rows: list = []
        self.current_id: int | None = None
        self._build()
        self.refresh()

    # ------------------------------------------------------------------
    def _build(self) -> None:
        outer = tk.Frame(self, bg=COLORS["bg"], padx=18, pady=8)
        outer.pack(fill="both", expand=True)
        outer.grid_columnconfigure(0, weight=1)
        outer.grid_rowconfigure(2, weight=1)
        outer.grid_rowconfigure(3, minsize=340, weight=0)

        # Панель фильтров в одну строку
        toolbar = theme.card(outer)
        toolbar.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        tk.Frame(toolbar, bg=COLORS["accent"], height=2).pack(fill="x")
        box = tk.Frame(toolbar, bg=COLORS["card"], padx=12, pady=8)
        box.pack(fill="x")

        self.search_var = tk.StringVar()
        self.search = widgets.SearchEntry(box, self.search_var,
                                          "Поиск по номеру или отправителю", 29)
        self.search.pack(side="left", padx=(0, 8))
        self.search.bind("<Return>", lambda _e: self.refresh())

        self.status_var = tk.StringVar(value="Все статусы")
        self.status_combo = ttk.Combobox(
            box, textvariable=self.status_var, state="readonly", width=16,
            values=["Все статусы"] + config.STATUSES)
        self.status_combo.pack(side="left", padx=(0, 8))
        self.status_combo.bind("<<ComboboxSelected>>", lambda _e: self.refresh())

        self.class_var = tk.StringVar(value="Все классы")
        classes = ["Все классы"] + [f"{c['code']} - {c['name']}"
                                    for c in self.service.classes()]
        self.class_combo = ttk.Combobox(
            box, textvariable=self.class_var, state="readonly", width=24,
            values=classes)
        self.class_combo.pack(side="left", padx=(0, 8))
        self.class_combo.bind("<<ComboboxSelected>>", lambda _e: self.refresh())

        tk.Label(box, text="с", bg=COLORS["card"], fg=COLORS["muted"],
                 font=(theme.FONT_FAMILY, 8, "bold")).pack(side="left",
                                                           padx=(0, 4))
        self.date_from_var = tk.StringVar()
        self.date_from = ttk.Entry(box, textvariable=self.date_from_var,
                                   width=10)
        self.date_from.pack(side="left", padx=(0, 6))
        tk.Label(box, text="по", bg=COLORS["card"], fg=COLORS["muted"],
                 font=(theme.FONT_FAMILY, 8, "bold")).pack(side="left",
                                                           padx=(0, 4))
        self.date_to_var = tk.StringVar()
        self.date_to = ttk.Entry(box, textvariable=self.date_to_var, width=10)
        self.date_to.pack(side="left", padx=(0, 10))

        theme.make_button(box, "Найти", self.refresh, "primary").pack(
            side="left", padx=(0, 6))
        theme.make_button(box, "Сбросить", self.reset_filters,
                          "secondary").pack(side="left")
        theme.make_button(box, "Обновить", self.refresh_all,
                          "secondary").pack(side="left", padx=(6, 0))
        theme.make_button(box, "Новая партия", self.new_shipment,
                          "primary").pack(side="right")

        # Показатели
        kpi = tk.Frame(outer, bg=COLORS["bg"])
        kpi.grid(row=1, column=0, sticky="ew", pady=(0, 8))
        self.kpi_cards = {}
        for key, label, color in [
                ("shipments", "ПАРТИЙ", COLORS["accent"]),
                ("active", "В РАБОТЕ", COLORS["info"]),
                ("items", "ГРУЗОВЫХ МЕСТ", COLORS["success"]),
                ("violations", "НАРУШЕНИЙ", COLORS["danger"]),
                ("incidents", "ИНЦИДЕНТОВ", COLORS["warning"])]:
            card = widgets.StatCard(kpi, label, "-", accent=color)
            card.pack(side="left", fill="x", expand=True, padx=(0, 8))
            self.kpi_cards[key] = card

        # Таблица
        table_card = theme.card(outer)
        table_card.grid(row=2, column=0, sticky="nsew")
        table_card.grid_rowconfigure(1, weight=1)
        table_card.grid_columnconfigure(0, weight=1)
        table_head = tk.Frame(table_card, bg=COLORS["card"], padx=12, pady=7)
        table_head.grid(row=0, column=0, sticky="ew")
        tk.Label(table_head, text="Журнал партий", bg=COLORS["card"],
                 fg=COLORS["text"],
                 font=(theme.FONT_FAMILY, 12, "bold")).pack(side="left")
        self.count_label = tk.Label(table_head, text="", bg=COLORS["card"],
                                    fg=COLORS["muted"],
                                    font=(theme.FONT_FAMILY, 8))
        self.count_label.pack(side="left", padx=(10, 0))
        tk.Label(table_head, text="Двойной щелчок открывает карточку",
                 bg=COLORS["card"], fg=COLORS["muted"],
                 font=(theme.FONT_FAMILY, 8)).pack(side="right")

        columns = [
            ("number", "Номер", 110, "w"),
            ("date", "Дата", 88, "center"),
            ("flight", "Рейс", 68, "center"),
            ("destination", "Назначение", 145, "w"),
            ("shipper", "Отправитель", 330, "w"),
            ("status", "Статус", 115, "w"),
            ("places", "Мест", 52, "center"),
            ("weight", "Вес, кг", 76, "e"),
            ("class", "Класс", 52, "center"),
            ("items", "Позиций", 62, "center"),
            ("result", "Проверка", 115, "w"),
            ("viol", "Наруш.", 62, "center"),
        ]
        self.tree_frame, self.tree = widgets.make_tree(table_card, columns,
                                                       height=8)
        self.tree_frame.grid(row=1, column=0, sticky="nsew", padx=10,
                             pady=(0, 10))
        self.tree.bind("<<TreeviewSelect>>", self.on_select)
        self.tree.bind("<Double-1>", lambda _e: self.edit_shipment())
        self.empty = widgets.EmptyState(
            table_card, "Партии не найдены",
            "Измените условия поиска или добавьте партию.")

        # Нижняя карточка партии
        self.detail = theme.card(outer)
        self.detail.grid(row=3, column=0, sticky="nsew", pady=(8, 0))
        self.detail.configure(height=340)
        self.detail.pack_propagate(False)
        self._build_detail()

    def _build_detail(self) -> None:
        tk.Frame(self.detail, bg=COLORS["accent"], height=3).pack(fill="x")
        head = tk.Frame(self.detail, bg=COLORS["card"], padx=14, pady=7)
        head.pack(fill="x")
        left = tk.Frame(head, bg=COLORS["card"])
        left.pack(side="left", fill="x", expand=True)
        self.detail_title = tk.Label(left, text="Выберите партию",
                                     bg=COLORS["card"], fg=COLORS["text"],
                                     font=(theme.FONT_FAMILY, 14, "bold"),
                                     anchor="w")
        self.detail_title.pack(side="left")
        self.status_pill = widgets.StatusPill(left, "")
        self.status_pill.pack(side="left", padx=(12, 0))

        actions = tk.Frame(head, bg=COLORS["card"])
        actions.pack(side="right")
        self.btn_edit = theme.make_button(actions, "Изменить",
                                          self.edit_shipment, "secondary")
        self.btn_edit.pack(side="left", padx=(0, 4))
        self.btn_inspect = theme.make_button(actions, "Проверка",
                                             self.new_inspection, "primary")
        self.btn_inspect.pack(side="left", padx=(0, 4))
        self.btn_accept = theme.make_button(actions, "Допустить",
                                            lambda: self.set_status("допущена"),
                                            "secondary")
        self.btn_accept.pack(side="left", padx=(0, 4))
        self.btn_load = theme.make_button(actions, "Загрузить",
                                          lambda: self.set_status("загружена"),
                                          "secondary")
        self.btn_load.pack(side="left", padx=(0, 4))
        self.btn_close = theme.make_button(actions, "Закрыть",
                                           lambda: self.set_status("закрыта"),
                                           "secondary")
        self.btn_close.pack(side="left", padx=(0, 4))
        self.btn_reject = theme.make_button(actions, "Отклонить",
                                            lambda: self.set_status("отклонена"),
                                            "danger")
        self.btn_reject.pack(side="left", padx=(0, 4))
        self.btn_delete = theme.make_button(actions, "Удалить",
                                            self.delete_shipment, "danger")
        self.btn_delete.pack(side="left")

        body = tk.Frame(self.detail, bg=COLORS["card"], padx=14, pady=2)
        body.pack(fill="x")
        body.grid_columnconfigure(0, weight=1)

        self.info = tk.Frame(body, bg=COLORS["card"])
        self.info.grid(row=0, column=0, sticky="nw")
        self.info_labels = {}
        for idx, (key, label) in enumerate([
                ("date", "Дата приёма"), ("flight", "Рейс"),
                ("shipper", "Отправитель"), ("consignee", "Получатель"),
                ("carrier", "Перевозчик"), ("destination", "Назначение"),
                ("location", "Место хранения"), ("awb", "Накладная")]):
            lbl = widgets.labeled_value(
                self.info, label, "-", row=idx // 4, column=idx % 4,
                wraplength=150)
            self.info_labels[key] = lbl

        stats = tk.Frame(body, bg=COLORS["card"])
        stats.grid(row=0, column=1, sticky="ne", padx=(20, 0))
        self.stat_places = widgets.StatCard(stats, "МЕСТ", "-",
                                            accent=COLORS["info"])
        self.stat_places.pack(side="left", fill="x", expand=True, padx=(0, 6))
        self.stat_weight = widgets.StatCard(stats, "ВЕС, КГ", "-",
                                            accent=COLORS["accent"])
        self.stat_weight.pack(side="left", fill="x", expand=True, padx=(0, 6))
        self.stat_viol = widgets.StatCard(stats, "НАРУШЕНИЙ", "-",
                                          accent=COLORS["danger"])
        self.stat_viol.pack(side="left", fill="x", expand=True)

        self.tabs = ttk.Notebook(self.detail)
        self.tabs.pack(fill="both", expand=True, padx=10, pady=(2, 8))

        items_tab = tk.Frame(self.tabs, bg=COLORS["card"])
        self.tabs.add(items_tab, text="Грузовые места")
        item_cols = [
            ("un", "ООН", 80, "w"),
            ("name", "Наименование", 430, "w"),
            ("class", "Кл.", 50, "center"),
            ("places", "Мест", 55, "center"),
            ("weight", "Брутто", 70, "e"),
            ("group", "Группа", 65, "center"),
            ("loc", "Место", 75, "w"),
            ("status", "Статус", 95, "w"),
            ("card", "Авар. карта", 120, "w"),
            ("notes", "Примечание", 200, "w"),
        ]
        self.items_frame, self.items_tree = widgets.make_tree(
            items_tab, item_cols, height=1)
        self.items_frame.pack(fill="both", expand=True)
        item_actions = tk.Frame(items_tab, bg=COLORS["card"], pady=3)
        item_actions.pack(fill="x")
        self.btn_item_add = theme.make_button(item_actions, "Добавить",
                                              self.add_item, "secondary")
        self.btn_item_add.pack(side="left", padx=(0, 4))
        self.btn_item_edit = theme.make_button(item_actions, "Изменить",
                                               self.edit_item, "secondary")
        self.btn_item_edit.pack(side="left", padx=(0, 4))
        self.btn_item_delete = theme.make_button(item_actions, "Удалить",
                                                 self.delete_item, "danger")
        self.btn_item_delete.pack(side="left")

        inspections_tab = tk.Frame(self.tabs, bg=COLORS["card"])
        self.tabs.add(inspections_tab, text="Проверки")
        ins_cols = [
            ("date", "Дата", 105, "center"),
            ("inspector", "Инспектор", 230, "w"),
            ("kind", "Вид", 110, "w"),
            ("result", "Результат", 130, "w"),
            ("viol", "Наруш.", 65, "center"),
        ]
        self.ins_frame, self.ins_tree = widgets.make_tree(
            inspections_tab, ins_cols, height=2)
        self.ins_frame.pack(fill="both", expand=True)
        theme.make_button(inspections_tab, "Открыть проверки",
                          lambda: self.app.show_page("inspections"),
                          "secondary").pack(anchor="e", pady=3)

        history_tab = tk.Frame(self.tabs, bg=COLORS["card"])
        self.tabs.add(history_tab, text="История")
        hist_cols = [
            ("date", "Дата", 145, "center"),
            ("old", "Было", 130, "w"),
            ("new", "Стало", 130, "w"),
            ("comment", "Комментарий", 480, "w"),
        ]
        self.hist_frame, self.hist_tree = widgets.make_tree(
            history_tab, hist_cols, height=2)
        self.hist_frame.pack(fill="both", expand=True)

    # ------------------------------------------------------------------
    def refresh(self) -> None:
        status = self.status_var.get()
        if status == "Все статусы":
            status = ""
        class_text = self.class_var.get()
        class_code = ""
        if class_text != "Все классы":
            class_code = class_text.split(" - ", 1)[0]
        try:
            date_from = parse_date(self.date_from_var.get()) if self.date_from_var.get().strip() else ""
            date_to = parse_date(self.date_to_var.get()) if self.date_to_var.get().strip() else ""
        except AppError as exc:
            widgets.show_error(self, "Проверьте период", exc.message, exc.hint)
            return
        try:
            self.rows = self.service.list_shipments(
                search=self.search.value(), status=status,
                class_code=class_code, date_from=date_from, date_to=date_to)
        except AppError as exc:
            widgets.show_error(self, "Ошибка выборки", exc.message, exc.hint)
            return
        table = []
        tags = []
        for row in self.rows:
            table.append([
                row["number"], format_date(row["accepted_at"]),
                row["flight_no"], row["destination"], row["shipper"],
                row["status"], str(row["total_places"]),
                f"{row['total_weight_kg']:.1f}", row["max_class_code"],
                str(row["item_count"]), row["last_result"] or "-",
                str(row["violation_count"]),
            ])
            tags.append("status_" + row["status"])
        for status_name, color in config.STATUS_BG.items():
            self.tree.tag_configure("status_" + status_name, background=color)
        widgets.fill_tree(self.tree, table, tags)
        self.count_label.configure(text=f"{len(table)} записей")
        try:
            dashboard = self.service.dashboard()
        except Exception:
            dashboard = {}
        for key, card in self.kpi_cards.items():
            card.set(str(dashboard.get(key, 0)))
        if table:
            self.empty.hide()
            pending = getattr(self.app, "pending_shipment_id", None)
            index = 0
            if pending:
                for i, row in enumerate(self.rows):
                    if row["id"] == pending:
                        index = i
                        break
                self.app.pending_shipment_id = None
            self.tree.selection_set(str(index))
            self.tree.see(str(index))
            self.on_select()
            self.update_idletasks()
        else:
            self.empty.show()
            self.clear_detail()

    def reset_filters(self) -> None:
        self.search.clear()
        self.status_var.set("Все статусы")
        self.class_var.set("Все классы")
        self.date_from_var.set("")
        self.date_to_var.set("")
        self.refresh()

    def refresh_all(self) -> None:
        """Полностью перерисовывает журнал партий."""
        self.rows = []
        self.current_id = None
        self.tree.delete(*self.tree.get_children())
        self.clear_detail()
        self.refresh()
        self.app.set_status("Таблица партий обновлена")

    def on_select(self, _event=None) -> None:
        idx = widgets.tree_selected_index(self.tree)
        if idx is None or idx >= len(self.rows):
            return
        self.current_id = self.rows[idx]["id"]
        self.load_detail(self.current_id)

    def load_detail(self, shipment_id: int) -> None:
        try:
            row = self.service.get_shipment(shipment_id)
            items = self.service.shipment_items(shipment_id)
            inspections = self.service.shipment_inspections(shipment_id)
            history = self.service.shipment_history(shipment_id)
        except AppError as exc:
            widgets.show_error(self, "Ошибка", exc.message, exc.hint)
            return
        self.detail_title.configure(text=f"Партия {row['number']}")
        self.status_pill.set(row["status"])
        values = {
            "date": format_date(row["accepted_at"]),
            "flight": row["flight_no"],
            "shipper": row["shipper"],
            "consignee": row["consignee"],
            "carrier": row["carrier"],
            "destination": row["destination"],
            "location": row["location_code"] or "-",
            "awb": row["awb_no"],
        }
        for key, value in values.items():
            self.info_labels[key].configure(text=value)
        self.stat_places.set(str(row["total_places"]),
                             f"{row['item_count']} позиций")
        self.stat_weight.set(f"{row['total_weight_kg']:.1f}",
                             f"рейс {row['flight_no']}", COLORS["accent"])
        self.stat_viol.set(str(row["violation_count"]),
                           "открытых", COLORS["danger"]
                           if row["violation_count"] else COLORS["success"])

        item_table = []
        for item in items:
            item_table.append([
                item["un_code"], item["proper_name"], item["class_code"],
                str(item["places"]), f"{item['gross_weight_kg']:.1f}",
                item["packing_group"], item["location_code"] or "-",
                item["status"], item["emergency_card"],
                item["notes"] or "-",
            ])
        widgets.fill_tree(self.items_tree, item_table)

        ins_table = []
        for ins in inspections:
            ins_table.append([
                format_dt(ins["started_at"]), ins["inspector"],
                ins["kind"], ins["result"], str(ins["violations"]),
            ])
        widgets.fill_tree(self.ins_tree, ins_table)

        hist_table = []
        for h in history:
            hist_table.append([
                format_dt(h["changed_at"]), h["old_status"] or "-",
                h["new_status"], h["comment"],
            ])
        widgets.fill_tree(self.hist_tree, hist_table)
        self._update_buttons(row["status"])

    def clear_detail(self) -> None:
        self.current_id = None
        self.detail_title.configure(text="Выберите партию")
        self.status_pill.set("")
        for lbl in self.info_labels.values():
            lbl.configure(text="-")
        self.stat_places.set("-")
        self.stat_weight.set("-")
        self.stat_viol.set("-")
        for tree in (self.items_tree, self.ins_tree, self.hist_tree):
            tree.delete(*tree.get_children())
        self._update_buttons("")

    def _update_buttons(self, status: str) -> None:
        state = "normal" if self.current_id else "disabled"
        editable = ("зарегистрирована", "на проверке")
        self.btn_edit.configure(
            state="normal" if self.current_id and status in editable
            else "disabled")
        self.btn_inspect.configure(
            state="normal" if self.current_id and status in editable
            else "disabled")
        self.btn_delete.configure(state=state)
        self.btn_accept.configure(
            state="normal" if self.current_id and status in
            ("зарегистрирована", "на проверке") else "disabled")
        self.btn_reject.configure(
            state="normal" if self.current_id and status in
            ("зарегистрирована", "на проверке", "допущена") else "disabled")
        self.btn_load.configure(
            state="normal" if self.current_id and status == "допущена"
            else "disabled")
        self.btn_close.configure(
            state="normal" if self.current_id and status == "загружена"
            else "disabled")
        items_state = ("normal" if self.current_id and status in
                       ("зарегистрирована", "на проверке") else "disabled")
        for btn in (self.btn_item_add, self.btn_item_edit, self.btn_item_delete):
            btn.configure(state=items_state)

    # ------------------------------------------------------------------
    def _select_shipment(self, shipment_id: int | None) -> None:
        if not shipment_id:
            return
        for index, row in enumerate(self.rows):
            if row["id"] == shipment_id:
                self.tree.selection_set(str(index))
                self.tree.see(str(index))
                self.on_select()
                self.update_idletasks()
                return

    def _select_item(self, item_id: int | None) -> None:
        if not item_id or not self.current_id:
            return
        self.tabs.select(0)
        items = self.service.shipment_items(self.current_id)
        for index, item in enumerate(items):
            if item["id"] == item_id:
                self.items_tree.selection_set(str(index))
                self.items_tree.see(str(index))
                self.update_idletasks()
                return

    def _select_inspection(self, inspection_id: int | None) -> None:
        if not inspection_id or not self.current_id:
            return
        self.tabs.select(1)
        inspections = self.service.shipment_inspections(self.current_id)
        for index, inspection in enumerate(inspections):
            if inspection["id"] == inspection_id:
                self.ins_tree.selection_set(str(index))
                self.ins_tree.see(str(index))
                self.update_idletasks()
                return

    def _items_editable(self) -> bool:
        if not self.current_id:
            return False
        row = self.service.get_shipment(self.current_id)
        if row["status"] not in ("зарегистрирована", "на проверке"):
            widgets.show_info(
                self, "Партия уже допущена",
                "Состав груза можно менять только до допуска партии. "
                "Для изменений создайте новую партию или повторную проверку.")
            return False
        return True

    def new_shipment(self) -> None:
        dialog = ShipmentDialog(self, self.service, self.app)
        result = dialog.show_modal()
        if result:
            new_id = dialog.result_id
            self.refresh()
            if not any(row["id"] == new_id for row in self.rows):
                self.search.clear()
                self.status_var.set("Все статусы")
                self.class_var.set("Все классы")
                self.date_from_var.set("")
                self.date_to_var.set("")
                self.refresh()
            self._select_shipment(new_id)
            self.app.set_status("Партия зарегистрирована")

    def edit_shipment(self) -> None:
        if not self.current_id:
            return
        current = self.current_id
        dialog = ShipmentDialog(self, self.service, self.app,
                                shipment_id=current)
        if dialog.show_modal():
            self.refresh()
            self._select_shipment(current)
            self.app.set_status("Данные партии обновлены")

    def delete_shipment(self) -> None:
        if not self.current_id:
            return
        if not widgets.ask_confirm(
                self, "Удалить партию?",
                "Партия и связанные с ней грузовые места, проверки и нарушения "
                "будут удалены. Действие нельзя отменить.",
                "Удалить", danger=True):
            return
        try:
            self.service.delete_shipment(self.current_id)
            self.refresh()
            self.app.set_status("Партия удалена")
        except AppError as exc:
            widgets.show_error(self, "Не удалось удалить", exc.message, exc.hint)

    def set_status(self, status: str) -> None:
        if not self.current_id:
            return
        labels = {"допущена": "допустить партию к перевозке",
                  "отклонена": "отклонить партию",
                  "загружена": "отметить партию как загруженную",
                  "закрыта": "закрыть партию"}
        if not widgets.ask_confirm(
                self, "Изменить статус?",
                f"Требуется {labels.get(status, 'изменить статус')}. "
                "Переход будет записан в историю.",
                "Подтвердить", danger=status == "отклонена"):
            return
        try:
            self.service.set_shipment_status(self.current_id, status)
            current = self.current_id
            self.refresh()
            self._select_shipment(current)
            self.app.set_status("Статус партии изменён")
        except AppError as exc:
            widgets.show_error(self, "Не удалось изменить статус",
                               exc.message, exc.hint)

    def new_inspection(self) -> None:
        if not self.current_id:
            return
        current = self.current_id
        from .inspection_dialog import InspectionDialog
        dialog = InspectionDialog(self, self.service, self.app,
                                  shipment_id=current)
        if dialog.show_modal():
            inspection_id = dialog.result_id
            self.refresh()
            self._select_shipment(current)
            self._select_inspection(inspection_id)
            self.app.set_status("Проверка сохранена")

    def add_item(self) -> None:
        if not self.current_id:
            return
        if not self._items_editable():
            return
        current = self.current_id
        from .item_dialog import ItemDialog
        dialog = ItemDialog(self, self.service, self.app,
                            shipment_id=current)
        if dialog.show_modal():
            item_id = dialog.result_id
            self.refresh()
            self._select_shipment(current)
            self._select_item(item_id)
            self.app.set_status("Грузовое место добавлено")

    def edit_item(self) -> None:
        idx = widgets.tree_selected_index(self.items_tree)
        if idx is None or not self.current_id:
            widgets.show_info(self, "Выберите место",
                              "Выберите грузовое место в таблице.")
            return
        if not self._items_editable():
            return
        current = self.current_id
        items = self.service.shipment_items(current)
        if idx >= len(items):
            return
        from .item_dialog import ItemDialog
        dialog = ItemDialog(self, self.service, self.app,
                            shipment_id=current,
                            item=items[idx])
        if dialog.show_modal():
            item_id = dialog.result_id
            self.refresh()
            self._select_shipment(current)
            self._select_item(item_id)
            self.app.set_status("Грузовое место изменено")

    def delete_item(self) -> None:
        idx = widgets.tree_selected_index(self.items_tree)
        if idx is None or not self.current_id:
            return
        if not self._items_editable():
            return
        current = self.current_id
        items = self.service.shipment_items(current)
        if idx >= len(items):
            return
        if not widgets.ask_confirm(self, "Удалить грузовое место?",
                                   f"{items[idx]['un_code']} - "
                                   f"{items[idx]['proper_name']}",
                                   "Удалить", danger=True):
            return
        try:
            self.service.delete_item(items[idx]["id"])
            self.refresh()
            self._select_shipment(current)
            self.tabs.select(0)
            self.update_idletasks()
            self.app.set_status("Грузовое место удалено")
        except AppError as exc:
            widgets.show_error(self, "Не удалось удалить", exc.message, exc.hint)


class ShipmentDialog(widgets.FormDialog):
    def __init__(self, parent: tk.Misc, service: DgService, app,
                 shipment_id: int | None = None):
        self.service = service
        self.app = app
        self.shipment_id = shipment_id
        self.row = service.get_shipment(shipment_id) if shipment_id else None
        super().__init__(parent, "Новая партия" if not shipment_id
                         else "Изменение партии",
                         "Регистрация опасного груза к воздушной перевозке",
                         width=620, height=690)
        self._build_fields()

    def _build_fields(self) -> None:
        row = self.row
        self.number_var = tk.StringVar(
            value=row["number"] if row else self.service.next_shipment_number())
        self.awb_var = tk.StringVar(
            value=row["awb_no"] if row else self.service.next_awb())
        self.date_var = tk.StringVar(
            value=format_date(row["accepted_at"]) if row else
            date.today().strftime(config.DATE_FMT))
        self.flight_var = tk.StringVar(value=row["flight_no"] if row else "")
        self.dest_var = tk.StringVar(value=row["destination"] if row else "")
        self.notes_var = tk.StringVar(value=row["notes"] if row else "")

        self.add_field("Номер партии", ttk.Entry(self.body, textvariable=self.number_var))
        self.add_field("Номер авианакладной",
                       ttk.Entry(self.body, textvariable=self.awb_var))
        self.add_field("Дата приёма (ДД.ММ.ГГГГ)",
                       ttk.Entry(self.body, textvariable=self.date_var))
        self.add_field("Номер рейса", ttk.Entry(self.body, textvariable=self.flight_var))
        self.add_field("Аэропорт назначения",
                       ttk.Entry(self.body, textvariable=self.dest_var))

        self.shippers = self.service.counterparties("отправитель")
        self.consignees = self.service.counterparties("получатель")
        self.carriers = self.service.counterparties("перевозчик")
        self.locations = self.service.locations()

        self.shipper_combo = self._combo([x["name"] for x in self.shippers],
                                         row["shipper"] if row else None)
        self.add_field("Грузоотправитель", self.shipper_combo)
        self.consignee_combo = self._combo([x["name"] for x in self.consignees],
                                           row["consignee"] if row else None)
        self.add_field("Грузополучатель", self.consignee_combo)
        self.carrier_combo = self._combo([x["name"] for x in self.carriers],
                                         row["carrier"] if row else None)
        self.add_field("Перевозчик", self.carrier_combo)
        self.location_combo = self._combo(
            [f"{x['code']} - {x['name']}" for x in self.locations],
            self._location_display(row["location_code"]) if row else None)
        self.add_field("Место хранения", self.location_combo)
        self.add_field("Примечание", ttk.Entry(self.body, textvariable=self.notes_var))

    def _combo(self, values: list[str], selected: str | None) -> ttk.Combobox:
        combo = ttk.Combobox(self.body, values=values, state="readonly")
        if selected and selected in values:
            combo.set(selected)
        elif values:
            combo.current(0)
        return combo

    def _location_display(self, code: str | None) -> str | None:
        for loc in self.locations:
            if loc["code"] == code:
                return f"{loc['code']} - {loc['name']}"
        return None

    def on_save(self) -> None:
        shipper_idx = self.shipper_combo.current()
        consignee_idx = self.consignee_combo.current()
        carrier_idx = self.carrier_combo.current()
        location_idx = self.location_combo.current()
        if min(shipper_idx, consignee_idx, carrier_idx) < 0:
            raise AppError("Выберите отправителя, получателя и перевозчика.")
        data = {
            "number": self.number_var.get(),
            "awb_no": self.awb_var.get(),
            "accepted_at_text": self.date_var.get(),
            "flight_no": self.flight_var.get(),
            "destination": self.dest_var.get(),
            "shipper_id": self.shippers[shipper_idx]["id"],
            "consignee_id": self.consignees[consignee_idx]["id"],
            "carrier_id": self.carriers[carrier_idx]["id"],
            "location_id": self.locations[location_idx]["id"]
            if location_idx >= 0 else None,
            "notes": self.notes_var.get(),
        }
        if self.shipment_id:
            self.service.update_shipment(self.shipment_id, data)
            self.result_id = self.shipment_id
        else:
            self.result_id = self.service.create_shipment(data)
