# -*- coding: utf-8 -*-
"""Страница справочников."""
from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from ..db import AppError
from ..services import DgService, format_date, parse_date
from . import theme, widgets
from .theme import COLORS


class ReferenceTab(tk.Frame):
    def __init__(self, parent: tk.Misc, service: DgService, title: str,
                 columns: list[tuple[str, str, int, str]], loader,
                 readonly: bool = False):
        super().__init__(parent, bg=COLORS["bg"])
        self.service = service
        self.columns = columns
        self.loader = loader
        self.readonly = readonly
        self.rows: list = []
        self._build(title)

    def _build(self, title: str) -> None:
        bar = tk.Frame(self, bg=COLORS["bg"], pady=6)
        bar.pack(fill="x")
        self.search_var = tk.StringVar()
        self.search = widgets.SearchEntry(bar, self.search_var, "Поиск", 28)
        self.search.pack(side="left", padx=(0, 8))
        self.search.bind("<Return>", lambda _e: self.refresh())
        theme.make_button(bar, "Найти", self.refresh, "secondary").pack(
            side="left", padx=(0, 6))
        theme.make_button(bar, "Сбросить", self.reset, "secondary").pack(
            side="left")
        if not self.readonly:
            theme.make_button(bar, "Добавить", self.add, "primary").pack(
                side="right", padx=(6, 0))
            theme.make_button(bar, "Изменить", self.edit,
                              "secondary").pack(side="right")
        self.count_label = tk.Label(bar, text="", bg=COLORS["bg"],
                                    fg=COLORS["muted"],
                                    font=(theme.FONT_FAMILY, 8))
        self.count_label.pack(side="right", padx=(0, 10))

        card = theme.card(self)
        card.pack(fill="both", expand=True)
        self.tree_frame, self.tree = widgets.make_tree(card, self.columns,
                                                       height=18)
        self.tree_frame.pack(fill="both", expand=True, padx=8, pady=8)
        self.tree.bind("<Double-1>", lambda _e: self.edit())

    def refresh(self) -> None:
        try:
            self.rows = self.loader()
        except AppError as exc:
            widgets.show_error(self, "Ошибка", exc.message, exc.hint)
            return
        query = self.search.value().strip().lower()
        if query:
            self.rows = [
                row for row in self.rows
                if any(query in str(row[key]).lower()
                       for key, *_ in self.columns)]
        table = []
        for row in self.rows:
            table.append([str(row[key]) if row[key] is not None else "-"
                          for key, *_ in self.columns])
        widgets.fill_tree(self.tree, table)
        self.count_label.configure(text=f"{len(table)} записей")
        self.update_idletasks()

    def select_id(self, row_id: int | None) -> None:
        if not row_id:
            return
        for index, row in enumerate(self.rows):
            if row["id"] == row_id:
                self.tree.selection_set(str(index))
                self.tree.see(str(index))
                self.update_idletasks()
                return

    def reset(self) -> None:
        self.search.clear()
        self.refresh()

    def selected(self):
        idx = widgets.tree_selected_index(self.tree)
        if idx is None or idx >= len(self.rows):
            return None
        return self.rows[idx]

    def add(self) -> None:
        pass

    def edit(self) -> None:
        pass


class ReferencesPage(tk.Frame):
    def __init__(self, parent: tk.Misc, app, service: DgService):
        super().__init__(parent, bg=COLORS["bg"])
        self.app = app
        self.service = service
        outer = tk.Frame(self, bg=COLORS["bg"], padx=18, pady=10)
        outer.pack(fill="both", expand=True)
        self.tabs = ttk.Notebook(outer)
        self.tabs.pack(fill="both", expand=True)
        self._build_tabs()
        self.refresh()

    def _build_tabs(self) -> None:
        self.class_tab = ReferenceTab(
            self.tabs, self.service, "Классы опасности",
            [("code", "Код", 70, "center"), ("name", "Название", 260, "w"),
             ("description", "Описание", 800, "w")],
            lambda: self.service.classes(), readonly=True)
        self.tabs.add(self.class_tab, text="Классы")

        self.un_tab = UntTab(self.tabs, self.service)
        self.tabs.add(self.un_tab, text="Номера ООН")

        self.loc_tab = LocationTab(self.tabs, self.service)
        self.tabs.add(self.loc_tab, text="Места хранения")

        self.cp_tab = CounterpartyTab(self.tabs, self.service)
        self.tabs.add(self.cp_tab, text="Контрагенты")

        self.staff_tab = StaffTab(self.tabs, self.service)
        self.tabs.add(self.staff_tab, text="Сотрудники")

        self.train_tab = ReferenceTab(
            self.tabs, self.service, "Обучение",
            [("full_name", "Сотрудник", 190, "w"),
             ("program", "Программа", 500, "w"),
             ("completed_at", "Проведено", 95, "center"),
             ("valid_until", "Действует до", 105, "center"),
             ("state", "Состояние", 100, "w")],
            lambda: self.service.trainings(), readonly=True)
        self.tabs.add(self.train_tab, text="Обучение")

        self.check_tab = CheckItemTab(self.tabs, self.service)
        self.tabs.add(self.check_tab, text="Чек-лист")

    def refresh(self) -> None:
        for tab in (self.class_tab, self.un_tab, self.loc_tab, self.cp_tab,
                    self.staff_tab, self.train_tab, self.check_tab):
            tab.refresh()


# ----------------------------------------------------------------------
class ReferenceDialog(widgets.FormDialog):
    def __init__(self, parent: tk.Misc, title: str, fields: list[dict],
                 initial=None):
        self.fields = fields
        self.initial = initial
        height = 260 + len(fields) * 62
        super().__init__(parent, title, "", width=620,
                         height=min(820, height))
        self.widgets = {}
        self.value_maps = {}
        self._build_fields()

    def _build_fields(self) -> None:
        for field in self.fields:
            key, label = field["key"], field["label"]
            kind = field.get("type", "entry")
            initial = self.initial[key] if self.initial is not None else None
            if kind == "combo":
                values = field["values"]
                displays = [x[0] for x in values]
                widget = ttk.Combobox(self.body, state="readonly",
                                      values=displays)
                self.value_maps[key] = {x[0]: x[1] for x in values}
                if initial is not None:
                    for display, value in values:
                        if value == initial:
                            widget.set(display)
                            break
                if not widget.get() and displays:
                    widget.current(0)
            elif kind == "text":
                widget = widgets.make_text(self.body, height=3)
                if initial:
                    widgets.text_set(widget, str(initial))
            elif kind == "check":
                var = tk.BooleanVar(value=bool(initial))
                widget = ttk.Checkbutton(self.body, variable=var,
                                         text=field.get("hint", ""))
                self.widgets[key] = var
                self.add_field(label, widget)
                continue
            else:
                var = tk.StringVar(value="" if initial is None else str(initial))
                widget = ttk.Entry(self.body, textvariable=var)
                self.widgets[key] = var
                self.add_field(label, widget, field.get("hint", ""))
                continue
            self.widgets[key] = widget
            self.add_field(label, widget, field.get("hint", ""))

    def on_save(self) -> None:
        result = {}
        for field in self.fields:
            key = field["key"]
            kind = field.get("type", "entry")
            if kind == "check":
                result[key] = 1 if self.widgets[key].get() else 0
            elif kind == "combo":
                widget = self.widgets[key]
                if not widget.get():
                    raise AppError(f"Выберите значение: {field['label']}")
                result[key] = self.value_maps[key][widget.get()]
            elif kind == "text":
                result[key] = widgets.text_get(self.widgets[key])
            else:
                result[key] = self.widgets[key].get().strip()
            if field.get("required") and not result[key]:
                raise AppError(f"Не заполнено поле: {field['label']}")
        self.result = result


class UntTab(ReferenceTab):
    def __init__(self, parent: tk.Misc, service: DgService):
        super().__init__(
            parent, service, "Номера ООН",
            [("un_code", "Номер", 90, "w"),
             ("proper_name", "Наименование", 875, "w"),
             ("class_code", "Класс", 60, "center"),
             ("packing_group", "Группа", 65, "center"),
             ("air_forbidden", "Запрет", 65, "center")],
            service.un_numbers)

    def refresh(self) -> None:
        super().refresh()
        for row in self.tree.get_children():
            values = list(self.tree.item(row, "values"))
            if len(values) >= 5:
                values[4] = "да" if values[4] == "1" else "нет"
            self.tree.item(row, values=values)

    def _fields(self):
        return [
            {"key": "un_code", "label": "Номер ООН", "required": True},
            {"key": "proper_name", "label": "Надлежащее наименование",
             "required": True},
            {"key": "class_id", "label": "Класс опасности", "type": "combo",
             "values": [(f"{c['code']} - {c['name']}", c["id"])
                        for c in self.service.classes()]},
            {"key": "packing_group", "label": "Группа упаковки",
             "type": "combo",
             "values": [(x, x) for x in ["I", "II", "III", "-"]]},
            {"key": "special_provisions", "label": "Особые положения"},
            {"key": "erg_code", "label": "Код аварийных действий"},
            {"key": "air_forbidden", "label": "Запрещён к воздушной перевозке",
             "type": "check"},
            {"key": "notes", "label": "Примечание"},
        ]

    def add(self) -> None:
        dialog = ReferenceDialog(self, "Новый номер ООН", self._fields())
        result = dialog.show_modal()
        if result:
            try:
                new_id = self.service.save_un_number(result)
                self.refresh()
                self.select_id(new_id)
            except AppError as exc:
                widgets.show_error(self, "Не удалось сохранить",
                                   exc.message, exc.hint)

    def edit(self) -> None:
        row = self.selected()
        if row is None:
            return
        dialog = ReferenceDialog(self, "Изменение номера ООН", self._fields(),
                                 dict(row))
        result = dialog.show_modal()
        if result:
            try:
                new_id = self.service.save_un_number(result, row["id"])
                self.refresh()
                self.select_id(new_id)
            except AppError as exc:
                widgets.show_error(self, "Не удалось сохранить",
                                   exc.message, exc.hint)


class LocationTab(ReferenceTab):
    def __init__(self, parent: tk.Misc, service: DgService):
        super().__init__(
            parent, service, "Места хранения",
            [("code", "Код", 60, "w"), ("name", "Название", 300, "w"),
             ("kind", "Тип", 100, "w"), ("temperature", "Режим", 90, "w"),
             ("capacity_kg", "Вместимость, кг", 110, "e"),
             ("allowed_classes", "Классы", 400, "w")],
            service.locations)

    def _fields(self):
        return [
            {"key": "code", "label": "Код", "required": True},
            {"key": "name", "label": "Название", "required": True},
            {"key": "kind", "label": "Тип", "type": "combo",
             "values": [(x, x) for x in ["склад", "площадка", "изолятор",
                                         "холодильник"]]},
            {"key": "temperature", "label": "Температурный режим"},
            {"key": "capacity_kg", "label": "Вместимость, кг",
             "required": True},
            {"key": "allowed_classes", "label": "Допустимые классы"},
            {"key": "notes", "label": "Примечание"},
        ]

    def add(self) -> None:
        dialog = ReferenceDialog(self, "Новое место хранения", self._fields())
        result = dialog.show_modal()
        if result:
            try:
                new_id = self.service.save_location(result)
                self.refresh()
                self.select_id(new_id)
            except AppError as exc:
                widgets.show_error(self, "Не удалось сохранить",
                                   exc.message, exc.hint)

    def edit(self) -> None:
        row = self.selected()
        if row is None:
            return
        dialog = ReferenceDialog(self, "Изменение места хранения",
                                 self._fields(), dict(row))
        result = dialog.show_modal()
        if result:
            try:
                new_id = self.service.save_location(result, row["id"])
                self.refresh()
                self.select_id(new_id)
            except AppError as exc:
                widgets.show_error(self, "Не удалось сохранить",
                                   exc.message, exc.hint)


class CounterpartyTab(ReferenceTab):
    def __init__(self, parent: tk.Misc, service: DgService):
        super().__init__(
            parent, service, "Контрагенты",
            [("name", "Наименование", 450, "w"), ("kind", "Тип", 110, "w"),
             ("country", "Страна", 95, "w"), ("city", "Город", 110, "w"),
             ("contact", "Контакт", 350, "w")],
            service.counterparties)

    def _fields(self):
        return [
            {"key": "name", "label": "Наименование", "required": True},
            {"key": "kind", "label": "Тип", "type": "combo",
             "values": [(x, x) for x in ["отправитель", "получатель",
                                         "перевозчик"]]},
            {"key": "country", "label": "Страна", "required": True},
            {"key": "city", "label": "Город", "required": True},
            {"key": "address", "label": "Адрес"},
            {"key": "contact", "label": "Контакт"},
            {"key": "permit_no", "label": "Номер разрешения"},
        ]

    def add(self) -> None:
        dialog = ReferenceDialog(self, "Новый контрагент", self._fields())
        result = dialog.show_modal()
        if result:
            try:
                new_id = self.service.save_counterparty(result)
                self.refresh()
                self.select_id(new_id)
            except AppError as exc:
                widgets.show_error(self, "Не удалось сохранить",
                                   exc.message, exc.hint)

    def edit(self) -> None:
        row = self.selected()
        if row is None:
            return
        dialog = ReferenceDialog(self, "Изменение контрагента",
                                 self._fields(), dict(row))
        result = dialog.show_modal()
        if result:
            try:
                new_id = self.service.save_counterparty(result, row["id"])
                self.refresh()
                self.select_id(new_id)
            except AppError as exc:
                widgets.show_error(self, "Не удалось сохранить",
                                   exc.message, exc.hint)


class StaffTab(ReferenceTab):
    def __init__(self, parent: tk.Misc, service: DgService):
        super().__init__(
            parent, service, "Сотрудники",
            [("full_name", "Сотрудник", 400, "w"),
             ("position", "Должность", 300, "w"),
             ("dg_categories", "Категории", 110, "w"),
             ("hired_at", "Принят", 95, "center"),
             ("active", "Работает", 75, "center")],
            service.staff)

    def refresh(self) -> None:
        super().refresh()
        for row in self.tree.get_children():
            values = list(self.tree.item(row, "values"))
            if len(values) >= 4:
                values[3] = format_date(values[3])
            if len(values) >= 5:
                values[4] = "да" if values[4] == "1" else "нет"
            self.tree.item(row, values=values)

    def _fields(self):
        return [
            {"key": "full_name", "label": "ФИО", "required": True},
            {"key": "position", "label": "Должность", "required": True},
            {"key": "department", "label": "Подразделение"},
            {"key": "dg_categories", "label": "Категории допуска"},
            {"key": "hired_at", "label": "Дата приёма (ДД.ММ.ГГГГ)",
             "required": True},
            {"key": "active", "label": "Работает", "type": "check"},
        ]

    def _prepare(self, data: dict) -> dict:
        data = dict(data)
        data["hired_at"] = parse_date(data["hired_at"], "дата приёма")
        return data

    def add(self) -> None:
        dialog = ReferenceDialog(self, "Новый сотрудник", self._fields())
        result = dialog.show_modal()
        if result:
            try:
                new_id = self.service.save_staff(self._prepare(result))
                self.refresh()
                self.select_id(new_id)
            except AppError as exc:
                widgets.show_error(self, "Не удалось сохранить",
                                   exc.message, exc.hint)

    def edit(self) -> None:
        row = self.selected()
        if row is None:
            return
        initial = dict(row)
        initial["hired_at"] = format_date(initial["hired_at"])
        dialog = ReferenceDialog(self, "Изменение сотрудника",
                                 self._fields(), initial)
        result = dialog.show_modal()
        if result:
            try:
                new_id = self.service.save_staff(self._prepare(result), row["id"])
                self.refresh()
                self.select_id(new_id)
            except AppError as exc:
                widgets.show_error(self, "Не удалось сохранить",
                                   exc.message, exc.hint)


class CheckItemTab(ReferenceTab):
    def __init__(self, parent: tk.Misc, service: DgService):
        super().__init__(
            parent, service, "Чек-лист",
            [("code", "Код", 55, "w"), ("category", "Категория", 110, "w"),
             ("text", "Пункт", 700, "w"), ("critical", "Критич.", 60, "center")],
            service.check_items)

    def refresh(self) -> None:
        super().refresh()
        for row in self.tree.get_children():
            values = list(self.tree.item(row, "values"))
            if len(values) >= 4:
                values[3] = "да" if values[3] == "1" else "нет"
            self.tree.item(row, values=values)

    def _fields(self):
        return [
            {"key": "code", "label": "Код", "required": True},
            {"key": "category", "label": "Категория", "type": "combo",
             "values": [(x, x) for x in ["документы", "упаковка", "маркировка",
                                         "совместимость", "крепление",
                                         "экипаж"]]},
            {"key": "text", "label": "Пункт проверки", "required": True},
            {"key": "reference", "label": "Нормативная ссылка"},
            {"key": "critical", "label": "Критический пункт", "type": "check"},
        ]

    def add(self) -> None:
        dialog = ReferenceDialog(self, "Новый пункт чек-листа", self._fields())
        result = dialog.show_modal()
        if result:
            try:
                new_id = self.service.save_check_item(result)
                self.refresh()
                self.select_id(new_id)
            except AppError as exc:
                widgets.show_error(self, "Не удалось сохранить",
                                   exc.message, exc.hint)

    def edit(self) -> None:
        row = self.selected()
        if row is None:
            return
        dialog = ReferenceDialog(self, "Изменение пункта чек-листа",
                                 self._fields(), dict(row))
        result = dialog.show_modal()
        if result:
            try:
                new_id = self.service.save_check_item(result, row["id"])
                self.refresh()
                self.select_id(new_id)
            except AppError as exc:
                widgets.show_error(self, "Не удалось сохранить",
                                   exc.message, exc.hint)
