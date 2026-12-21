# -*- coding: utf-8 -*-
"""Страница отчётов."""
from __future__ import annotations

import tkinter as tk
from datetime import datetime
from tkinter import filedialog, ttk

from .. import config
from ..db import AppError
from ..services import DgService, format_date, month_bounds
from . import theme, widgets
from .theme import COLORS


class ReportsPage(tk.Frame):
    def __init__(self, parent: tk.Misc, app, service: DgService):
        super().__init__(parent, bg=COLORS["bg"])
        self.app = app
        self.service = service
        self.oper_rows: list = []
        self.sum_rows: list = []
        self.prob_rows: list = []
        self._build()
        self.refresh()

    def _build(self) -> None:
        outer = tk.Frame(self, bg=COLORS["bg"], padx=18, pady=10)
        outer.pack(fill="both", expand=True)
        self.tabs = ttk.Notebook(outer)
        self.tabs.pack(fill="both", expand=True)
        self._build_operational()
        self._build_summary()
        self._build_problems()

    # ------------------------------------------------------------------
    def _period_combo(self, parent: tk.Misc, var: tk.StringVar) -> ttk.Combobox:
        combo = ttk.Combobox(
            parent, textvariable=var, state="readonly", width=16,
            values=["Текущий месяц", "Текущий квартал", "Текущий год",
                    "Все данные"])
        combo.current(2)
        return combo

    def _build_operational(self) -> None:
        tab = tk.Frame(self.tabs, bg=COLORS["bg"])
        self.tabs.add(tab, text="Оперативный")
        bar = theme.card(tab)
        bar.pack(fill="x", padx=2, pady=(8, 6))
        box = tk.Frame(bar, bg=COLORS["card"], padx=14, pady=10)
        box.pack(fill="x")
        tk.Label(box, text="Период", bg=COLORS["card"], fg=COLORS["muted"],
                 font=(theme.FONT_FAMILY, 8, "bold")).grid(row=0, column=0,
                                                          sticky="w")
        self.oper_period = tk.StringVar(value="Текущий год")
        self._period_combo(box, self.oper_period).grid(row=1, column=0,
                                                       padx=(0, 10))
        tk.Label(box, text="Статус", bg=COLORS["card"], fg=COLORS["muted"],
                 font=(theme.FONT_FAMILY, 8, "bold")).grid(row=0, column=1,
                                                           sticky="w")
        self.oper_status = tk.StringVar(value="Все статусы")
        ttk.Combobox(box, textvariable=self.oper_status, state="readonly",
                     width=18,
                     values=["Все статусы"] + config.STATUSES).grid(
            row=1, column=1, padx=(0, 10))
        theme.make_button(box, "Сформировать", self.build_operational,
                          "primary").grid(row=1, column=2, padx=(0, 6))

        self.oper_stats = tk.Frame(tab, bg=COLORS["bg"])
        self.oper_stats.pack(fill="x", padx=2, pady=(0, 6))
        self.oper_cards = {}
        for key, label, color in [("shipments", "ПАРТИЙ", COLORS["info"]),
                                  ("places", "МЕСТ", COLORS["accent"]),
                                  ("weight", "ВЕС, КГ", COLORS["success"]),
                                  ("violations", "НАРУШЕНИЙ", COLORS["danger"])]:
            card = widgets.StatCard(self.oper_stats, label, "-", accent=color)
            card.pack(side="left", fill="x", expand=True, padx=(0, 6))
            self.oper_cards[key] = card

        card = theme.card(tab)
        card.pack(fill="both", expand=True, padx=2, pady=(0, 2))
        head = tk.Frame(card, bg=COLORS["card"], padx=8, pady=4)
        head.pack(fill="x")
        tk.Label(head, text="Оперативный отчёт", bg=COLORS["card"],
                 fg=COLORS["text"],
                 font=(theme.FONT_FAMILY, 10, "bold")).pack(side="left")
        self.oper_result_label = tk.Label(
            head, text="", bg=COLORS["card"], fg=COLORS["muted"],
            font=(theme.FONT_FAMILY, 8))
        self.oper_result_label.pack(side="left", padx=(10, 0))
        theme.make_button(head, "Экспорт в CSV", lambda: self.export("oper"),
                          "secondary").pack(side="right")
        columns = [
            ("number", "Партия", 95, "w"),
            ("date", "Дата", 80, "center"),
            ("flight", "Рейс", 70, "center"),
            ("destination", "Назначение", 100, "w"),
            ("shipper", "Отправитель", 320, "w"),
            ("status", "Статус", 105, "w"),
            ("places", "Мест", 50, "center"),
            ("weight", "Вес, кг", 75, "e"),
            ("viol", "Наруш.", 55, "center"),
            ("result", "Проверка", 105, "w"),
        ]
        self.oper_frame, self.oper_tree = widgets.make_tree(card, columns,
                                                            height=17)
        self.oper_frame.pack(fill="both", expand=True, padx=8, pady=8)

    def _build_summary(self) -> None:
        tab = tk.Frame(self.tabs, bg=COLORS["bg"])
        self.tabs.add(tab, text="Сводный")
        bar = theme.card(tab)
        bar.pack(fill="x", padx=2, pady=(8, 6))
        box = tk.Frame(bar, bg=COLORS["card"], padx=14, pady=10)
        box.pack(fill="x")
        tk.Label(box, text="Период", bg=COLORS["card"], fg=COLORS["muted"],
                 font=(theme.FONT_FAMILY, 8, "bold")).grid(row=0, column=0,
                                                          sticky="w")
        self.sum_period = tk.StringVar(value="Текущий год")
        self._period_combo(box, self.sum_period).grid(row=1, column=0,
                                                      padx=(0, 10))
        tk.Label(box, text="Группировка", bg=COLORS["card"],
                 fg=COLORS["muted"],
                 font=(theme.FONT_FAMILY, 8, "bold")).grid(row=0, column=1,
                                                           sticky="w")
        self.sum_group = tk.StringVar(value="По классу опасности")
        ttk.Combobox(box, textvariable=self.sum_group, state="readonly",
                     width=24,
                     values=["По классу опасности", "По месяцам",
                             "По статусу партии"]).grid(row=1, column=1,
                                                        padx=(0, 10))
        theme.make_button(box, "Сформировать", self.build_summary,
                          "primary").grid(row=1, column=2, padx=(0, 6))

        self.sum_stats = tk.Frame(tab, bg=COLORS["bg"])
        self.sum_stats.pack(fill="x", padx=2, pady=(0, 6))
        self.sum_cards = {}
        for key, label, color in [("groups", "ГРУПП", COLORS["info"]),
                                  ("shipments", "ПАРТИЙ", COLORS["accent"]),
                                  ("weight", "ВЕС, КГ", COLORS["success"]),
                                  ("violations", "НАРУШЕНИЙ", COLORS["danger"])]:
            card = widgets.StatCard(self.sum_stats, label, "-", accent=color)
            card.pack(side="left", fill="x", expand=True, padx=(0, 6))
            self.sum_cards[key] = card

        card = theme.card(tab)
        card.pack(fill="both", expand=True, padx=2, pady=(0, 2))
        head = tk.Frame(card, bg=COLORS["card"], padx=8, pady=4)
        head.pack(fill="x")
        tk.Label(head, text="Сводный отчёт", bg=COLORS["card"],
                 fg=COLORS["text"],
                 font=(theme.FONT_FAMILY, 10, "bold")).pack(side="left")
        self.sum_result_label = tk.Label(
            head, text="", bg=COLORS["card"], fg=COLORS["muted"],
            font=(theme.FONT_FAMILY, 8))
        self.sum_result_label.pack(side="left", padx=(10, 0))
        theme.make_button(head, "Экспорт в CSV", lambda: self.export("sum"),
                          "secondary").pack(side="right")
        columns = [
            ("group", "Группа", 740, "w"),
            ("shipments", "Партий", 80, "center"),
            ("items", "Позиций", 80, "center"),
            ("places", "Мест", 70, "center"),
            ("weight", "Вес, кг", 95, "e"),
            ("viol", "Нарушений", 90, "center"),
        ]
        self.sum_frame, self.sum_tree = widgets.make_tree(card, columns,
                                                          height=17)
        self.sum_frame.pack(fill="both", expand=True, padx=8, pady=8)

    def _build_problems(self) -> None:
        tab = tk.Frame(self.tabs, bg=COLORS["bg"])
        self.tabs.add(tab, text="Проблемный")
        bar = theme.card(tab)
        bar.pack(fill="x", padx=2, pady=(8, 6))
        box = tk.Frame(bar, bg=COLORS["card"], padx=14, pady=10)
        box.pack(fill="x")
        tk.Label(box, text="Проблемные области: нарушения, партии без проверки, "
                           "просроченное обучение.",
                 bg=COLORS["card"], fg=COLORS["muted"],
                 font=(theme.FONT_FAMILY, 9)).pack(side="left")
        theme.make_button(box, "Сформировать", self.build_problems,
                          "primary").pack(side="right", padx=(6, 0))

        card = theme.card(tab)
        card.pack(fill="both", expand=True, padx=2, pady=(6, 2))
        head = tk.Frame(card, bg=COLORS["card"], padx=8, pady=4)
        head.pack(fill="x")
        tk.Label(head, text="Проблемный отчёт", bg=COLORS["card"],
                 fg=COLORS["text"],
                 font=(theme.FONT_FAMILY, 10, "bold")).pack(side="left")
        self.prob_result_label = tk.Label(
            head, text="", bg=COLORS["card"], fg=COLORS["muted"],
            font=(theme.FONT_FAMILY, 8))
        self.prob_result_label.pack(side="left", padx=(10, 0))
        theme.make_button(head, "Экспорт в CSV", lambda: self.export("prob"),
                          "secondary").pack(side="right")
        columns = [
            ("type", "Тип", 120, "w"),
            ("object", "Объект", 140, "w"),
            ("description", "Описание", 650, "w"),
            ("due", "Срок", 90, "center"),
            ("state", "Состояние", 150, "w"),
        ]
        self.prob_frame, self.prob_tree = widgets.make_tree(card, columns,
                                                            height=19)
        self.prob_frame.pack(fill="both", expand=True, padx=8, pady=8)

    # ------------------------------------------------------------------
    def refresh(self) -> None:
        self.build_operational()
        self.build_summary()
        self.build_problems()
        self.app.set_status("Отчёты сформированы")

    def _bounds(self, period: str) -> tuple[str, str]:
        mapping = {"Текущий месяц": "month", "Текущий квартал": "quarter",
                   "Текущий год": "year", "Все данные": "all"}
        return month_bounds(mapping.get(period, "year"))

    def build_operational(self) -> None:
        date_from, date_to = self._bounds(self.oper_period.get())
        status = self.oper_status.get()
        if status == "Все статусы":
            status = ""
        try:
            self.oper_rows = self.service.report_operational(
                date_from, date_to, status)
        except AppError as exc:
            widgets.show_error(self, "Ошибка отчёта", exc.message, exc.hint)
            return
        except Exception as exc:
            widgets.show_error(self, "Ошибка отчёта",
                               "Не удалось сформировать отчёт.", str(exc))
            return
        table = []
        for row in self.oper_rows:
            table.append([
                row["number"], format_date(row["accepted_at"]),
                row["flight_no"], row["destination"], row["shipper"],
                row["status"], str(row["total_places"]),
                f"{row['total_weight_kg']:.1f}", str(row["violation_count"]),
                row["last_result"] or "-",
            ])
        widgets.fill_tree(self.oper_tree, table)
        totals = self.service.report_totals(self.oper_rows)
        self.oper_cards["shipments"].set(str(totals["shipments"]))
        self.oper_cards["places"].set(str(totals["places"]))
        self.oper_cards["weight"].set(f"{totals['weight']:.0f}")
        self.oper_cards["violations"].set(str(totals["violations"]))
        if table:
            self.oper_result_label.configure(
                text=f"Сформировано: {len(table)} строк, {datetime.now():%H:%M:%S}")
        else:
            self.oper_result_label.configure(
                text="Нет данных за выбранный период")
        self.app.set_status(f"Оперативный отчёт: {len(table)} строк")

    def build_summary(self) -> None:
        date_from, date_to = self._bounds(self.sum_period.get())
        group = {"По классу опасности": "class", "По месяцам": "month",
                 "По статусу партии": "status"}.get(
            self.sum_group.get(), "class")
        try:
            self.sum_rows = self.service.report_summary(date_from, date_to,
                                                        group)
        except AppError as exc:
            widgets.show_error(self, "Ошибка отчёта", exc.message, exc.hint)
            return
        except Exception as exc:
            widgets.show_error(self, "Ошибка отчёта",
                               "Не удалось сформировать отчёт.", str(exc))
            return
        table = []
        for row in self.sum_rows:
            group_name = row["grp"]
            if group == "month" and group_name:
                try:
                    y, m = group_name.split("-")
                    group_name = f"{m}.{y}"
                except ValueError:
                    pass
            table.append([
                group_name, str(row["shipments"]), str(row["items"]),
                str(row["places"]), f"{row['weight']:.1f}",
                str(row["violations"]),
            ])
        widgets.fill_tree(self.sum_tree, table)
        totals = self.service.report_period_totals(date_from, date_to)
        self.sum_cards["groups"].set(str(len(table)))
        self.sum_cards["shipments"].set(str(totals.get("shipments", 0)))
        self.sum_cards["weight"].set(f"{totals.get('weight', 0):.0f}")
        self.sum_cards["violations"].set(str(totals.get("violations", 0)))
        if table:
            self.sum_result_label.configure(
                text=f"Сформировано: {len(table)} групп, {datetime.now():%H:%M:%S}")
        else:
            self.sum_result_label.configure(text="Нет данных за выбранный период")
        self.app.set_status(f"Сводный отчёт: {len(table)} групп")

    def build_problems(self) -> None:
        try:
            self.prob_rows = self.service.report_problems()
        except AppError as exc:
            widgets.show_error(self, "Ошибка отчёта", exc.message, exc.hint)
            return
        except Exception as exc:
            widgets.show_error(self, "Ошибка отчёта",
                               "Не удалось сформировать отчёт.", str(exc))
            return
        table = [[r["type"], r["object"], r["description"], r["due"], r["state"]]
                 for r in self.prob_rows]
        widgets.fill_tree(self.prob_tree, table)
        if table:
            self.prob_result_label.configure(
                text=f"Сформировано: {len(table)} записей, {datetime.now():%H:%M:%S}")
        else:
            self.prob_result_label.configure(text="Проблем не найдено")
        self.app.set_status(f"Проблемный отчёт: {len(table)} записей")

    # ------------------------------------------------------------------
    def export(self, kind: str) -> None:
        if kind == "oper":
            headers = ["Партия", "Дата", "Рейс", "Назначение", "Отправитель",
                       "Статус", "Мест", "Вес", "Нарушений", "Проверка"]
            rows = [[r["number"], format_date(r["accepted_at"]), r["flight_no"],
                     r["destination"], r["shipper"], r["status"],
                     r["total_places"], r["total_weight_kg"],
                     r["violation_count"], r["last_result"] or "-"]
                    for r in self.oper_rows]
        elif kind == "sum":
            headers = ["Группа", "Партий", "Позиций", "Мест", "Вес", "Нарушений"]
            rows = [[r["grp"], r["shipments"], r["items"], r["places"],
                     r["weight"], r["violations"]] for r in self.sum_rows]
        else:
            headers = ["Тип", "Объект", "Описание", "Срок", "Состояние"]
            rows = [[r["type"], r["object"], r["description"], r["due"],
                     r["state"]] for r in self.prob_rows]
        if not rows:
            widgets.show_info(
                self, "Нет данных",
                "Сначала сформируйте отчёт с непустым результатом.")
            return
        path = filedialog.asksaveasfilename(
            parent=self, defaultextension=".csv",
            filetypes=[("Файл CSV", "*.csv")],
            initialfile=f"report_{kind}_{datetime.now():%Y%m%d_%H%M}.csv")
        if not path:
            return
        try:
            self.service.export_csv(path, headers, rows)
            self.app.set_status(f"Отчёт сохранён: {path}")
            widgets.show_info(self, "Экспорт выполнен",
                              f"Файл сохранён:\n{path}")
        except Exception as exc:
            widgets.show_error(self, "Ошибка экспорта", str(exc))
