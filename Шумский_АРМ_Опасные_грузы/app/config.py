# -*- coding: utf-8 -*-
"""Общие настройки приложения."""
from __future__ import annotations

import os
import sys
from pathlib import Path

APP_NAME = "АРМ «Опасные грузы»"
APP_SHORT = "Опасные грузы"
APP_VERSION = "1.0.0"
APP_SUBTITLE = "АРМ инспектора по опасным грузам"


def _frozen() -> bool:
    return bool(getattr(sys, "frozen", False))


def _writable_root(exe_dir: Path) -> Path:
    """Каталог для базы и журнала: рядом с exe или в LOCALAPPDATA."""
    try:
        probe = exe_dir / ".dg_write_test"
        probe.write_text("1", encoding="utf-8")
        probe.unlink()
        return exe_dir
    except Exception:
        return Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "DgInspector"


if _frozen():
    BASE_DIR = Path(sys.executable).resolve().parent
    _RESOURCE_DIR = Path(getattr(sys, "_MEIPASS", BASE_DIR))
    _DATA_ROOT = _writable_root(BASE_DIR)
    DATA_DIR = _DATA_ROOT / "data"
    DB_PATH = DATA_DIR / "dg_inspector.db"
    SCHEMA_PATH = _RESOURCE_DIR / "db" / "schema.sql"
    SEED_PATH = _RESOURCE_DIR / "db" / "seed.sql"
    LOG_DIR = _DATA_ROOT / "logs"
    LOG_PATH = LOG_DIR / "app.log"
else:
    BASE_DIR = Path(__file__).resolve().parent.parent
    DATA_DIR = BASE_DIR / "data"
    DB_PATH = DATA_DIR / "dg_inspector.db"
    SCHEMA_PATH = BASE_DIR / "db" / "schema.sql"
    SEED_PATH = BASE_DIR / "db" / "seed.sql"
    LOG_DIR = BASE_DIR / "logs"
    LOG_PATH = LOG_DIR / "app.log"

DATE_FMT = "%d.%m.%Y"
SQL_DATE_FMT = "%Y-%m-%d"
DT_FMT = "%d.%m.%Y %H:%M"

STATUSES = ["зарегистрирована", "на проверке", "допущена",
            "загружена", "отклонена", "закрыта"]

STATUS_COLORS = {
    "зарегистрирована": "#3B6FA0",
    "на проверке": "#B7791F",
    "допущена": "#2E7D5B",
    "загружена": "#2F6F8F",
    "отклонена": "#B24A3F",
    "закрыта": "#6B7280",
}

STATUS_BG = {
    "зарегистрирована": "#E4EEF8",
    "на проверке": "#FBF1DC",
    "допущена": "#E3F2E9",
    "загружена": "#E1EEF3",
    "отклонена": "#F8E7E4",
    "закрыта": "#EEF0F2",
}

SHIPMENT_TRANSITIONS = {
    "зарегистрирована": ("на проверке", "отклонена"),
    "на проверке": ("допущена", "отклонена"),
    "допущена": ("загружена", "отклонена"),
    "загружена": ("закрыта",),
    "закрыта": (),
    "отклонена": (),
}

INSPECTION_RESULTS = ["не завершена", "соответствует", "замечания", "не соответствует"]

VIOLATION_STATUSES = ["открыто", "устранено", "просрочено", "отменено"]
VIOLATION_SEVERITIES = ["критическое", "существенное", "незначительное"]

INCIDENT_KINDS = ["утечка", "повреждение упаковки", "нарушение маркировки",
                  "возгорание", "отказ в перевозке", "прочее"]

TRAINING_STATES = {
    "действует": "#2E7D5B",
    "истекает": "#B7791F",
    "просрочено": "#B24A3F",
}
