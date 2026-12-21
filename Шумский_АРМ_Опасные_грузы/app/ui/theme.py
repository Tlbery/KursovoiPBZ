# -*- coding: utf-8 -*-
"""Единая визуальная тема приложения."""
from __future__ import annotations

import tkinter as tk
from tkinter import font as tkfont
from tkinter import ttk

COLORS = {
    "bg": "#F3F6F8",
    "card": "#FFFFFF",
    "panel": "#F8FBFC",
    "topbar": "#FFFFFF",
    "topbar_border": "#D9E3E8",
    "nav_text": "#5C6F7A",
    "nav_active": "#0F7C8A",
    "nav_hover": "#EAF4F6",
    # Совместимость с диалогами и старыми элементами
    "sidebar": "#0F7C8A",
    "sidebar_active": "#0B626D",
    "sidebar_hover": "#0B626D",
    "sidebar_text": "#E8F4F6",
    "sidebar_muted": "#A9C9CE",
    "accent": "#0F7C8A",
    "accent_hover": "#0B626D",
    "accent_light": "#E4F2F4",
    "gold": "#C99A2E",
    "text": "#1B2A33",
    "muted": "#6B7C87",
    "border": "#DCE5EA",
    "border_strong": "#C4D3DB",
    "danger": "#C0392B",
    "danger_light": "#F9E9E7",
    "warning": "#B7791F",
    "warning_light": "#FCF3E2",
    "info": "#2F6F9F",
    "info_light": "#E7F0F7",
    "success": "#2E8B57",
    "success_light": "#E6F3EC",
    "row_alt": "#F7FAFB",
    "selection": "#D6EDF1",
}

FONT_FAMILY = "Segoe UI"


def _pick_font(root: tk.Misc) -> str:
    families = set(tkfont.families(root))
    for candidate in ("Segoe UI", "Arial", "Tahoma"):
        if candidate in families:
            return candidate
    return "TkDefaultFont"


def setup_theme(root: tk.Tk) -> str:
    family = _pick_font(root)
    root.option_add("*Font", (family, 10))
    style = ttk.Style(root)
    try:
        style.theme_use("clam")
    except tk.TclError:
        pass

    style.configure(".", font=(family, 10), background=COLORS["bg"],
                    foreground=COLORS["text"])
    style.configure("TFrame", background=COLORS["bg"])
    style.configure("Card.TFrame", background=COLORS["card"])
    style.configure("Panel.TFrame", background=COLORS["panel"])
    style.configure("TLabel", background=COLORS["bg"], foreground=COLORS["text"])
    style.configure("Card.TLabel", background=COLORS["card"],
                    foreground=COLORS["text"])
    style.configure("Panel.TLabel", background=COLORS["panel"],
                    foreground=COLORS["text"])
    style.configure("Muted.TLabel", background=COLORS["bg"],
                    foreground=COLORS["muted"])
    style.configure("CardMuted.TLabel", background=COLORS["card"],
                    foreground=COLORS["muted"])
    style.configure("H1.TLabel", background=COLORS["bg"],
                    foreground=COLORS["text"], font=(family, 21, "bold"))
    style.configure("H2.TLabel", background=COLORS["card"],
                    foreground=COLORS["text"], font=(family, 14, "bold"))
    style.configure("H3.TLabel", background=COLORS["card"],
                    foreground=COLORS["text"], font=(family, 10, "bold"))

    style.configure("Primary.TButton", font=(family, 10, "bold"),
                    padding=(14, 7), background=COLORS["accent"],
                    foreground="#FFFFFF", borderwidth=0,
                    focuscolor=COLORS["accent"])
    style.map("Primary.TButton",
              background=[("active", COLORS["accent_hover"]),
                          ("disabled", "#A9CDD2")],
              foreground=[("disabled", "#F3F8F9")])
    style.configure("Secondary.TButton", font=(family, 10), padding=(12, 6),
                    background=COLORS["card"], foreground=COLORS["text"],
                    bordercolor=COLORS["border_strong"], borderwidth=1)
    style.map("Secondary.TButton",
              background=[("active", "#EDF5F6")],
              bordercolor=[("active", COLORS["accent"])])
    style.configure("Danger.TButton", font=(family, 10), padding=(12, 6),
                    background=COLORS["danger_light"],
                    foreground=COLORS["danger"],
                    bordercolor="#E8C6C1", borderwidth=1)
    style.map("Danger.TButton", background=[("active", "#F3D9D5")])
    style.configure("Ghost.TButton", font=(family, 10), padding=(10, 5),
                    background=COLORS["bg"], foreground=COLORS["accent"],
                    borderwidth=0)
    style.map("Ghost.TButton",
              background=[("active", COLORS["accent_light"])])

    style.configure("TEntry", padding=(8, 5), fieldbackground="#FFFFFF",
                    bordercolor=COLORS["border_strong"],
                    lightcolor=COLORS["border_strong"],
                    darkcolor=COLORS["border_strong"])
    style.map("TEntry", bordercolor=[("focus", COLORS["accent"])])
    style.configure("TCombobox", padding=(7, 5), fieldbackground="#FFFFFF",
                    bordercolor=COLORS["border_strong"], arrowsize=13)
    style.map("TCombobox", bordercolor=[("focus", COLORS["accent"])])
    style.configure("TCheckbutton", background=COLORS["card"],
                    foreground=COLORS["text"])
    style.map("TCheckbutton", background=[("active", COLORS["card"])])

    style.configure("Treeview", font=(family, 9), rowheight=28,
                    background=COLORS["card"], fieldbackground=COLORS["card"],
                    foreground=COLORS["text"], borderwidth=0)
    style.configure("Treeview.Heading", font=(family, 9, "bold"),
                    background="#EAF2F5", foreground=COLORS["text"],
                    relief="flat", padding=(7, 7))
    style.map("Treeview.Heading", background=[("active", "#DFEDF0")])
    style.map("Treeview",
              background=[("selected", COLORS["selection"])],
              foreground=[("selected", COLORS["text"])])
    style.configure("Treeview", bordercolor=COLORS["border"],
                    lightcolor=COLORS["border"],
                    darkcolor=COLORS["border"])

    style.configure("TNotebook", background=COLORS["bg"], borderwidth=0,
                    tabmargins=(0, 0, 0, 0))
    style.configure("TNotebook.Tab", font=(family, 10), padding=(14, 7),
                    background="#E9F1F3", foreground=COLORS["muted"],
                    borderwidth=0)
    style.map("TNotebook.Tab",
              background=[("selected", COLORS["card"]),
                          ("active", "#F0F7F8")],
              foreground=[("selected", COLORS["accent"]),
                          ("active", COLORS["text"])])

    style.configure("TSeparator", background=COLORS["border"])
    style.configure("TScrollbar", background="#D5E2E7",
                    troughcolor=COLORS["bg"], bordercolor=COLORS["bg"],
                    arrowcolor=COLORS["muted"])
    style.configure("TLabelframe", background=COLORS["card"],
                    bordercolor=COLORS["border"])
    style.configure("TLabelframe.Label", background=COLORS["card"],
                    foreground=COLORS["muted"], font=(family, 9, "bold"))
    return family


def font(size: int = 10, bold: bool = False, italic: bool = False) -> tuple:
    style = ("bold" if bold and not italic else
             "italic" if italic and not bold else
             "bold italic" if bold and italic else "normal")
    return (FONT_FAMILY, size, style)


def make_button(parent: tk.Misc, text: str, command, kind: str = "primary",
                width: int | None = None, **kwargs) -> ttk.Button:
    style = {
        "primary": "Primary.TButton",
        "secondary": "Secondary.TButton",
        "danger": "Danger.TButton",
        "ghost": "Ghost.TButton",
    }.get(kind, "Secondary.TButton")
    btn = ttk.Button(parent, text=text, command=command, style=style,
                     cursor="hand2", **kwargs)
    if width:
        btn.configure(width=width)
    return btn


def card(parent: tk.Misc, **kwargs) -> tk.Frame:
    return tk.Frame(parent, bg=COLORS["card"],
                    highlightbackground=COLORS["border"],
                    highlightthickness=1, bd=0, **kwargs)


def separator(parent: tk.Misc, bg: str | None = None) -> tk.Frame:
    return tk.Frame(parent, bg=bg or COLORS["border"], height=1)
