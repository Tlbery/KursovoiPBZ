# -*- coding: utf-8 -*-
"""Главное окно АРМ инспектора по опасным грузам."""
from __future__ import annotations

import logging
import tkinter as tk
from datetime import date
from pathlib import Path
from tkinter import messagebox, ttk

from .. import config
from ..db import AppError, Database
from ..services import DgService
from . import (incidents_page, inspections_page, references_page,
               reports_page, shipments_page, theme, violations_page, widgets)
from .theme import COLORS

log = logging.getLogger(__name__)

PAGE_META = {
    "shipments": ("Журнал партий",
                  "Регистрация, проверка и выпуск опасных грузов"),
    "inspections": ("Проверки",
                    "Документарные и физические проверки по чек-листу"),
    "violations": ("Нарушения",
                   "Несоответствия, сроки и меры устранения"),
    "incidents": ("Инциденты",
                  "Происшествия при обращении с опасными грузами"),
    "reports": ("Отчёты",
                "Оперативный, сводный и проблемный отчёты"),
    "references": ("Справочники",
                   "Классы, номера ООН, места хранения, персонал"),
}

NAV = [
    ("shipments", "Партии"),
    ("inspections", "Проверки"),
    ("violations", "Нарушения"),
    ("incidents", "Инциденты"),
    ("reports", "Отчёты"),
    ("references", "Справочники"),
]


class DgApp(tk.Tk):
    def __init__(self, db_path: Path | str = config.DB_PATH):
        super().__init__()
        self.app_db_path = Path(db_path)
        self.title(f"{config.APP_NAME} - {config.APP_SUBTITLE}")
        try:
            self.tk.call("tk", "scaling", 1.25)
        except tk.TclError:
            pass
        self.geometry("1440x920")
        self.minsize(1180, 740)
        self.configure(bg=COLORS["bg"])
        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self.report_callback_exception = self._handle_exception

        theme.setup_theme(self)
        self.family = theme.FONT_FAMILY

        self.db = Database(self.app_db_path)
        self.service = DgService(self.db)
        try:
            self.db.connect()
        except AppError as exc:
            messagebox.showerror(
                config.APP_NAME,
                f"{exc.message}\n{exc.hint}\n\n"
                "Пересоздайте базу командой: python db/build_db.py --force")
            raise SystemExit(1)

        self.pages: dict[str, tk.Frame] = {}
        self.nav_buttons: dict[str, tuple[tk.Button, tk.Frame]] = {}
        self.current_page = ""
        self._status_timer = None

        self._build_statusbar()
        self._build_topbar()
        self._build_main()
        self.show_page("shipments")
        self.after(100, self.refresh_status)

    # ------------------------------------------------------------------
    def _build_topbar(self) -> None:
        topbar = tk.Frame(self, bg=COLORS["topbar"], height=64)
        topbar.pack(side="top", fill="x")
        topbar.pack_propagate(False)
        inner = tk.Frame(topbar, bg=COLORS["topbar"], padx=20)
        inner.pack(fill="both", expand=True)

        logo = tk.Frame(inner, bg=COLORS["accent"], width=40, height=40)
        logo.pack(side="left", pady=12)
        logo.pack_propagate(False)
        tk.Label(logo, text="DG", bg=COLORS["accent"], fg="#FFFFFF",
                 font=(self.family, 13, "bold")).pack(expand=True)

        brand = tk.Frame(inner, bg=COLORS["topbar"], padx=10)
        brand.pack(side="left", fill="y")
        tk.Label(brand, text="ОПАСНЫЕ ГРУЗЫ", bg=COLORS["topbar"],
                 fg=COLORS["text"], font=(self.family, 12, "bold"),
                 anchor="w").pack(side="top", pady=(14, 0))
        tk.Label(brand, text="инспектор по опасным грузам",
                 bg=COLORS["topbar"], fg=COLORS["muted"],
                 font=(self.family, 8), anchor="w").pack(side="top")

        nav = tk.Frame(inner, bg=COLORS["topbar"])
        nav.pack(side="left", fill="y", padx=(30, 0))
        for key, label in NAV:
            item = tk.Frame(nav, bg=COLORS["topbar"])
            item.pack(side="left", fill="y", padx=(2, 2))
            btn = tk.Button(
                item, text=label, command=lambda k=key: self.show_page(k),
                bg=COLORS["topbar"], fg=COLORS["nav_text"],
                activebackground=COLORS["nav_hover"],
                activeforeground=COLORS["accent"], bd=0, relief="flat",
                padx=14, pady=8, font=(self.family, 10), cursor="hand2")
            btn.pack(side="top", fill="x", pady=(10, 0))
            line = tk.Frame(item, bg=COLORS["topbar"], height=3)
            line.pack(side="bottom", fill="x")
            btn.bind("<Enter>", lambda e, b=btn, k=key: self._nav_hover(b, k, True))
            btn.bind("<Leave>", lambda e, b=btn, k=key: self._nav_hover(b, k, False))
            self.nav_buttons[key] = (btn, line)

        right = tk.Frame(inner, bg=COLORS["topbar"])
        right.pack(side="right", fill="y")
        about = tk.Button(
            right, text="О программе", command=self.show_about,
            bg=COLORS["topbar"], fg=COLORS["muted"],
            activebackground=COLORS["nav_hover"],
            activeforeground=COLORS["accent"], bd=0, relief="flat",
            font=(self.family, 9), cursor="hand2")
        about.pack(side="left", padx=(0, 18))
        date_block = tk.Frame(right, bg=COLORS["topbar"])
        date_block.pack(side="left", fill="y")
        tk.Label(date_block, text=date.today().strftime("%d.%m.%Y"),
                 bg=COLORS["topbar"], fg=COLORS["text"],
                 font=(self.family, 10, "bold")).pack(side="top",
                                                      anchor="e", pady=(15, 0))
        tk.Label(date_block, text="рабочая дата", bg=COLORS["topbar"],
                 fg=COLORS["muted"], font=(self.family, 8)).pack(side="top",
                                                                  anchor="e")

        tk.Frame(self, bg=COLORS["topbar_border"], height=1).pack(
            side="top", fill="x")

    def _nav_hover(self, btn: tk.Button, key: str, entering: bool) -> None:
        if key == self.current_page:
            return
        btn.configure(bg=COLORS["nav_hover"] if entering
                      else COLORS["topbar"])

    def _build_main(self) -> None:
        main = tk.Frame(self, bg=COLORS["bg"])
        main.pack(side="top", fill="both", expand=True)
        main.grid_rowconfigure(1, weight=1)
        main.grid_columnconfigure(0, weight=1)

        header = tk.Frame(main, bg=COLORS["bg"], padx=22, pady=10)
        header.grid(row=0, column=0, sticky="ew")
        header.grid_columnconfigure(0, weight=1)
        self.page_title = tk.Label(header, text="", bg=COLORS["bg"],
                                   fg=COLORS["text"],
                                   font=(self.family, 21, "bold"), anchor="w")
        self.page_title.grid(row=0, column=0, sticky="w")
        self.page_subtitle = tk.Label(header, text="", bg=COLORS["bg"],
                                      fg=COLORS["muted"],
                                      font=(self.family, 9), anchor="w")
        self.page_subtitle.grid(row=1, column=0, sticky="w", pady=(2, 0))
        tk.Frame(header, bg=COLORS["accent"], width=42, height=3).grid(
            row=2, column=0, sticky="w", pady=(7, 0))

        self.page_host = tk.Frame(main, bg=COLORS["bg"])
        self.page_host.grid(row=1, column=0, sticky="nsew")
        self.page_host.grid_rowconfigure(0, weight=1)
        self.page_host.grid_columnconfigure(0, weight=1)

    def _build_statusbar(self) -> None:
        bar = tk.Frame(self, bg=COLORS["card"], height=28)
        bar.pack(side="bottom", fill="x")
        tk.Frame(bar, bg=COLORS["border"], height=1).pack(side="top", fill="x")
        self.status_left = tk.Label(bar, text="Готово", bg=COLORS["card"],
                                    fg=COLORS["muted"],
                                    font=(self.family, 8), anchor="w",
                                    padx=18)
        self.status_left.pack(side="left", fill="y")
        self.status_right = tk.Label(bar, text="", bg=COLORS["card"],
                                     fg=COLORS["muted"],
                                     font=(self.family, 8), anchor="e",
                                     padx=18)
        self.status_right.pack(side="right", fill="y")

    # ------------------------------------------------------------------
    def show_page(self, key: str) -> None:
        if key == self.current_page and key in self.pages:
            return
        if self.current_page and self.current_page in self.pages:
            self.pages[self.current_page].pack_forget()
        page = self.pages.get(key)
        if page is None:
            page = self._create_page(key)
            self.pages[key] = page
        page.pack(fill="both", expand=True)
        self.current_page = key
        title, subtitle = PAGE_META[key]
        self.page_title.configure(text=title)
        self.page_subtitle.configure(text=subtitle)
        for name, (btn, line) in self.nav_buttons.items():
            active = name == key
            btn.configure(
                fg=COLORS["accent"] if active else COLORS["nav_text"],
                bg=COLORS["topbar"],
                font=(self.family, 10, "bold" if active else "normal"))
            line.configure(bg=COLORS["accent"] if active
                           else COLORS["topbar"])
        if hasattr(page, "refresh"):
            try:
                page.refresh()
            except Exception:
                log.exception("Ошибка обновления страницы %s", key)
        self.refresh_status()

    def _create_page(self, key: str) -> tk.Frame:
        if key == "shipments":
            return shipments_page.ShipmentsPage(self.page_host, self,
                                                self.service)
        if key == "inspections":
            return inspections_page.InspectionsPage(self.page_host, self,
                                                    self.service)
        if key == "violations":
            return violations_page.ViolationsPage(self.page_host, self,
                                                  self.service)
        if key == "incidents":
            return incidents_page.IncidentsPage(self.page_host, self,
                                                self.service)
        if key == "reports":
            return reports_page.ReportsPage(self.page_host, self,
                                            self.service)
        if key == "references":
            return references_page.ReferencesPage(self.page_host, self,
                                                  self.service)
        raise ValueError(key)

    # ------------------------------------------------------------------
    def refresh_status(self) -> None:
        try:
            data = self.service.dashboard()
        except Exception:
            log.exception("Не удалось обновить строку состояния")
            return
        self.status_right.configure(
            text=(f"Партий: {data.get('shipments', 0)}  |  "
                  f"в работе: {data.get('active', 0)}  |  "
                  f"грузовых мест: {data.get('items', 0)}  |  "
                  f"нарушений: {data.get('violations', 0)}  |  "
                  f"инцидентов: {data.get('incidents', 0)}"))

    def set_status(self, text: str, timeout: int = 5000) -> None:
        self.status_left.configure(text=text)
        if self._status_timer:
            self.after_cancel(self._status_timer)
        self._status_timer = self.after(
            timeout, lambda: self.status_left.configure(text="Готово"))

    def show_about(self) -> None:
        widgets.show_info(
            self, "О программе",
            f"{config.APP_NAME} версия {config.APP_VERSION}\n\n"
            f"{config.APP_SUBTITLE}.\n\n"
            "Настольное приложение для регистрации партий опасных грузов, "
            "проверки по чек-листу, учёта нарушений и инцидентов, "
            "формирования отчётов.\n\n"
            f"База данных: {self.app_db_path}\n"
            "СУБД: SQLite 3, интерфейс: Python 3 и Tkinter\n\n"
            "Курсовой проект по дисциплине «Проектирование баз данных».\n"
            "Выполнил: Шумский И. Н., группа ИИ-28.",
            "Все данные в демонстрационной базе вымышленные "
            "и предназначены для учебных целей.")

    # ------------------------------------------------------------------
    def _handle_exception(self, exc_type, exc_value, exc_tb) -> None:
        log.error("Необработанная ошибка интерфейса",
                  exc_info=(exc_type, exc_value, exc_tb))
        try:
            widgets.show_error(
                self, "Непредвиденная ошибка",
                "Операция не выполнена. Подробности записаны в журнал.",
                f"{exc_type.__name__}: {exc_value}")
        except Exception:
            messagebox.showerror("Ошибка", str(exc_value))

    def _on_close(self) -> None:
        try:
            self.db.close()
        finally:
            self.destroy()
