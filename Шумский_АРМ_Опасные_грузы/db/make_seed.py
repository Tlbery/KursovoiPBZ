# -*- coding: utf-8 -*-
"""Генератор демонстрационных данных и файла seed.sql."""
from __future__ import annotations

import random
import sqlite3
from datetime import date, datetime, timedelta
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
SCHEMA = BASE_DIR / "db" / "schema.sql"
SEED = BASE_DIR / "db" / "seed.sql"
DB_PATH = BASE_DIR / "data" / "dg_inspector.db"

random.seed(20261213)

CLASSES = [
    (1, "1", "Взрывчатые вещества", "Взрывчатые вещества и изделия", "#E4572E"),
    (2, "2.1", "Легковоспламеняющиеся газы", "Газы, воспламеняющиеся на воздухе", "#F2A541"),
    (3, "2.2", "Невоспламеняющиеся газы", "Негорючие сжатые и сжиженные газы", "#5B8E7D"),
    (4, "2.3", "Токсичные газы", "Газы, опасные при вдыхании", "#8E6C88"),
    (5, "3", "Легковоспламеняющиеся жидкости", "Жидкости с низкой температурой вспышки", "#D1495B"),
    (6, "4.1", "Легковоспламеняющиеся твёрдые вещества", "Твёрдые вещества, способные гореть", "#B56576"),
    (7, "4.2", "Самовозгорающиеся вещества", "Вещества, самовозгорающиеся при контакте с воздухом", "#9C6644"),
    (8, "4.3", "Вещества, выделяющие горючие газы", "Опасны при контакте с водой", "#6D597A"),
    (9, "5.1", "Окисляющие вещества", "Поддерживают горение", "#F4A261"),
    (10, "5.2", "Органические пероксиды", "Термически нестабильные вещества", "#E76F51"),
    (11, "6.1", "Токсичные вещества", "Ядовитые вещества", "#7B2D26"),
    (12, "6.2", "Инфекционные вещества", "Биологические агенты", "#6A994E"),
    (13, "7", "Радиоактивные материалы", "Ионизирующее излучение", "#F2CC8F"),
    (14, "8", "Коррозионные вещества", "Разрушают материалы и ткани", "#4A6FA5"),
    (15, "9", "Прочие опасные вещества", "Литиевые батареи, сухой лёд и др.", "#6C757D"),
]

UNS = [
    ("UN1263", "Краска", "3", "II", "A3", "3L", 0),
    ("UN1993", "Легковоспламеняющаяся жидкость", "3", "II", "A3", "3L", 0),
    ("UN1203", "Бензин", "3", "II", "A3", "3L", 0),
    ("UN1170", "Этанол", "3", "II", "A3", "3L", 0),
    ("UN1090", "Ацетон", "3", "II", "A3", "3L", 0),
    ("UN1219", "Изопропанол", "3", "II", "A3", "3L", 0),
    ("UN1266", "Парфюмерная продукция", "3", "II", "A3", "3L", 0),
    ("UN1950", "Аэрозоли", "2.1", "-", "A1", "2L", 0),
    ("UN1978", "Пропан", "2.1", "-", "A1", "2L", 0),
    ("UN1013", "Углекислый газ", "2.2", "-", "A1", "2L", 0),
    ("UN1066", "Азот", "2.2", "-", "A1", "2L", 0),
    ("UN1072", "Кислород", "2.2", "-", "A1", "2L", 0),
    ("UN1005", "Аммиак безводный", "2.3", "-", "A1", "2R", 1),
    ("UN1050", "Хлороводород", "2.3", "-", "A1", "2R", 1),
    ("UN3480", "Литий-ионные аккумуляторы", "9", "-", "A154", "9H", 0),
    ("UN3481", "Литий-ионные аккумуляторы в оборудовании", "9", "-", "A154", "9H", 0),
    ("UN3090", "Литий-металлические аккумуляторы", "9", "-", "A154", "9H", 0),
    ("UN3091", "Литий-металлические аккумуляторы в оборудовании", "9", "-", "A154", "9H", 0),
    ("UN2794", "Аккумуляторы свинцово-кислотные", "8", "-", "A183", "8L", 0),
    ("UN2800", "Аккумуляторы никель-металлгидридные", "8", "-", "A183", "8L", 0),
    ("UN1992", "Легковоспламеняющаяся жидкость токсичная", "3", "II", "A3", "3L", 0),
    ("UN2924", "Легковоспламеняющаяся жидкость коррозионная", "3", "II", "A3", "3L", 0),
    ("UN3264", "Жидкость коррозионная кислая неорганическая", "8", "II", "A3", "8L", 0),
    ("UN3265", "Жидкость коррозионная кислая органическая", "8", "II", "A3", "8L", 0),
    ("UN1789", "Соляная кислота", "8", "II", "A3", "8L", 0),
    ("UN1824", "Гидроксид натрия", "8", "II", "A3", "8L", 0),
    ("UN1830", "Серная кислота", "8", "II", "A3", "8L", 0),
    ("UN2031", "Азотная кислота", "8", "II", "A3", "8L", 0),
    ("UN3082", "Вещество, опасное для окружающей среды, жидкое", "9", "III", "A97", "9L", 0),
    ("UN3077", "Вещество, опасное для окружающей среды, твёрдое", "9", "III", "A97", "9L", 0),
    ("UN2814", "Инфекционный материал", "6.2", "-", "A81", "6L", 0),
    ("UN3373", "Биологический материал категории B", "6.2", "-", "A81", "6L", 0),
    ("UN3291", "Медицинские отходы", "6.2", "-", "A81", "6L", 0),
    ("UN2911", "Радиоактивный материал, освобождённая упаковка", "7", "-", "A85", "7L", 0),
    ("UN3332", "Радиоактивный материал", "7", "-", "A85", "7L", 0),
    ("UN3166", "Транспортное средство", "9", "-", "A164", "9H", 0),
    ("UN3528", "Двигатель внутреннего сгорания", "3", "-", "A3", "3L", 0),
    ("UN3363", "Опасные грузы в оборудовании", "9", "-", "A118", "9H", 0),
    ("UN1845", "Сухой лёд", "9", "III", "A806", "9L", 0),
    ("UN1479", "Окисляющее вещество твёрдое", "5.1", "II", "A3", "5L", 0),
    ("UN3108", "Органический пероксид", "5.2", "II", "A3", "5L", 0),
    ("UN1361", "Уголь", "4.2", "III", "A3", "4L", 1),
    ("UN1402", "Карбид кальция", "4.3", "II", "A3", "4L", 0),
    ("UN1309", "Алюминиевый порошок", "4.1", "II", "A3", "4L", 0),
]

LOCATIONS = [
    ("S1", "Склад № 1", "склад", "обычный", 15000, "3, 8, 9"),
    ("S2", "Склад № 2", "склад", "обычный", 12000, "2, 4, 5"),
    ("IZ", "Изолятор", "изолятор", "обычный", 2000, "1, 6, 7"),
    ("HL", "Холодильник", "холодильник", "+2 ... +8", 800, "4.2, 6.2"),
    ("P1", "Площадка приёма", "площадка", "обычный", 5000, "3, 8, 9"),
    ("P2", "Площадка загрузки", "площадка", "обычный", 5000, "2, 3, 4, 5, 8, 9"),
]

COUNTERPARTIES = [
    ("ООО «ХимТрансЛогистик»", "отправитель", "Беларусь", "Минск", "ул. Промышленная, 14", "+375 17 245-18-30", "DG-BY-001"),
    ("ООО «ПромХимПоставка»", "отправитель", "Беларусь", "Гомель", "ул. Заводская, 8", "+375 232 41-22-15", "DG-BY-002"),
    ("ООО «МедТехСнаб»", "отправитель", "Беларусь", "Брест", "ул. Янки Купалы, 52", "+375 162 20-44-10", "DG-BY-003"),
    ("ООО «ЭнергоБат»", "отправитель", "Беларусь", "Витебск", "пр-т Строителей, 21", "+375 212 33-70-18", "DG-BY-004"),
    ("ООО «АгроХимСервис»", "отправитель", "Беларусь", "Гродно", "ул. Индустриальная, 5", "+375 152 55-12-09", "DG-BY-005"),
    ("ООО «БалтХимЭкспорт»", "отправитель", "Литва", "Вильнюс", "ул. Укмергес, 18", "+370 5 210-44-20", "DG-LT-014"),
    ("ООО «БрестКарго»", "получатель", "Беларусь", "Брест", "ул. Советская, 100", "+375 162 21-00-55", "DG-BY-101"),
    ("ООО «АвиаПлюс»", "получатель", "Беларусь", "Минск", "пр-т Независимости, 120", "+375 17 300-12-40", "DG-BY-102"),
    ("ООО «Северный Ветер»", "получатель", "Россия", "Москва", "Ленинградский пр-т, 45", "+7 495 780-33-12", "DG-RU-103"),
    ("ООО «ГлобалЛайн»", "получатель", "Польша", "Варшава", "ул. Пуллавская, 12", "+48 22 640-18-90", "DG-PL-104"),
    ("ООО «БелАвиаКарго»", "перевозчик", "Беларусь", "Минск", "аэропорт Минск-2", "+375 17 279-10-00", "AOC-BY-07"),
    ("ООО «ТрансЛогистик»", "перевозчик", "Беларусь", "Брест", "аэропорт Брест", "+375 162 29-44-00", "AOC-BY-11"),
]

STAFF = [
    ("Шумский Игорь Николаевич", "Инспектор по опасным грузам", "Служба опасных грузов", "1, 2, 3, 6", "2019-08-12", 1),
    ("Якимук Андрей Викторович", "Руководитель службы", "Служба опасных грузов", "1, 2, 3, 4, 5, 6", "2014-02-03", 1),
    ("Ковалёва Марина Сергеевна", "Инспектор по опасным грузам", "Служба опасных грузов", "2, 3, 4, 5", "2021-03-15", 1),
    ("Литвинчук Павел Олегович", "Инспектор по опасным грузам", "Служба опасных грузов", "6, 7, 8", "2020-11-09", 1),
    ("Савицкая Елена Ивановна", "Инспектор по опасным грузам", "Служба опасных грузов", "1, 3, 8, 9", "2018-06-25", 1),
    ("Гринько Дмитрий Валерьевич", "Инспектор по опасным грузам", "Служба опасных грузов", "2, 4, 5, 9", "2022-01-17", 1),
    ("Мороз Наталья Петровна", "Специалист по документам", "Служба опасных грузов", "1, 2, 3", "2023-09-01", 1),
    ("Белецкий Артём Игоревич", "Инспектор по опасным грузам", "Служба опасных грузов", "6, 7, 8, 9", "2024-04-08", 0),
]

TRAINING = [
    (1, "Базовый курс ИКАО по опасным грузам", "2025-09-15", "2027-09-14", "сдано", "DG-2025-014"),
    (1, "Перевозка литий-ионных аккумуляторов", "2026-02-10", "2028-02-09", "сдано", "DG-2026-021"),
    (2, "Базовый курс ИКАО по опасным грузам", "2025-05-20", "2027-05-19", "сдано", "DG-2025-007"),
    (2, "Организация перевозки радиоактивных материалов", "2025-11-12", "2027-11-11", "сдано", "DG-2025-031"),
    (3, "Базовый курс ИКАО по опасным грузам", "2025-10-06", "2027-10-05", "сдано", "DG-2025-018"),
    (3, "Инфекционные вещества категории B", "2026-01-22", "2028-01-21", "сдано", "DG-2026-004"),
    (4, "Базовый курс ИКАО по опасным грузам", "2024-12-03", "2026-12-02", "сдано", "DG-2024-029"),
    (4, "Инфекционные вещества категории B", "2025-03-18", "2027-03-17", "сдано", "DG-2025-009"),
    (5, "Базовый курс ИКАО по опасным грузам", "2025-08-27", "2027-08-26", "сдано", "DG-2025-012"),
    (5, "Организация перевозки радиоактивных материалов", "2024-11-14", "2026-11-13", "сдано", "DG-2024-025"),
    (6, "Базовый курс ИКАО по опасным грузам", "2026-03-05", "2028-03-04", "сдано", "DG-2026-008"),
    (6, "Перевозка литий-ионных аккумуляторов", "2025-07-09", "2027-07-08", "сдано", "DG-2025-011"),
    (7, "Базовый курс ИКАО по опасным грузам", "2025-04-11", "2027-04-10", "сдано", "DG-2025-005"),
    (8, "Базовый курс ИКАО по опасным грузам", "2025-06-16", "2027-06-15", "не сдано", "DG-2025-010"),
]

CHECK_ITEMS = [
    ("D01", "документы", "Декларация грузоотправителя заполнена и подписана", "ИКАО Doc 9284, ч. 4, гл. 8", 1),
    ("D02", "документы", "Авианакладная содержит отметку об опасном грузе", "ИКАО Doc 9284, ч. 4, гл. 8", 1),
    ("D03", "документы", "Свидетельство о подготовке персонала действительно", "ИКАО Doc 9284, ч. 1, гл. 4", 0),
    ("D04", "документы", "Разрешение на перевозку для класса 7", "ИКАО Doc 9284, ч. 4, гл. 8", 1),
    ("D05", "документы", "Аварийная карта приложена", "ИКАО Doc 9284, ч. 7", 0),
    ("U01", "упаковка", "Упаковка соответствует группе упаковки", "ИКАО Doc 9284, ч. 5", 1),
    ("U02", "упаковка", "Упаковка не повреждена и закрыта", "ИКАО Doc 9284, ч. 5", 1),
    ("U03", "упаковка", "Внутренняя упаковка и абсорбирующий материал", "ИКАО Doc 9284, ч. 5", 0),
    ("U04", "упаковка", "Совместимость грузов в одном месте", "ИКАО Doc 9284, ч. 9", 1),
    ("U05", "упаковка", "Масса и количество мест соответствуют декларации", "ИКАО Doc 9284, ч. 4", 0),
    ("M01", "маркировка", "Знаки опасности нанесены на двух сторонах", "ИКАО Doc 9284, ч. 7", 1),
    ("M02", "маркировка", "Номер ООН и надлежащее отгрузочное наименование", "ИКАО Doc 9284, ч. 7", 1),
    ("M03", "маркировка", "Маркировка литиевых батарей", "ИКАО Doc 9284, ч. 7", 0),
    ("M04", "маркировка", "Знак опасности для окружающей среды", "ИКАО Doc 9284, ч. 7", 0),
    ("C01", "крепление", "Груз закреплён, исключено смещение", "ИКАО Doc 9284, ч. 9", 1),
    ("C02", "крепление", "Погрузка выполнена с учётом центра тяжести", "ИКАО Doc 9284, ч. 9", 0),
    ("C03", "крепление", "Соблюдён противопожарный разрыв", "ИКАО Doc 9284, ч. 9", 0),
    ("E01", "экипаж", "Уведомление командиру воздушного судна передано", "ИКАО Doc 9284, ч. 9", 1),
    ("E02", "экипаж", "Экипаж ознакомлен с аварийными действиями", "ИКАО Doc 9284, ч. 9", 0),
    ("E03", "экипаж", "Сведения внесены в полётную документацию", "ИКАО Doc 9284, ч. 9", 0),
]

DESTINATIONS = ["Москва", "Варшава", "Вильнюс", "Рига", "Берлин", "Прага",
                "Стамбул", "Дубай", "Ташкент", "Ереван"]
FLIGHTS = ["B2 801", "B2 805", "B2 812", "7W 102", "7W 108", "B2 830", "5N 214"]
PACKING = ["картонная коробка", "пластиковый барабан", "металлический барабан",
           "деревянный ящик", "комбинированная упаковка"]


def q(value):
    if value is None:
        return "NULL"
    if isinstance(value, (int, float)):
        return str(value)
    return "'" + str(value).replace("'", "''") + "'"


def class_id_by_code(code):
    for row in CLASSES:
        if row[1] == code:
            return row[0]
    raise KeyError(code)


def un_id_by_code(code):
    for idx, row in enumerate(UNS, start=1):
        if row[0] == code:
            return idx
    raise KeyError(code)


def build_shipments():
    shipments = []
    # 30 партий: (дата, статус, число грузовых позиций)
    year = 2026
    month_day = [
        (1, 12), (1, 26), (2, 9), (2, 23),
        (3, 10), (3, 24), (4, 7), (4, 21),
        (5, 12), (5, 26), (6, 9), (6, 23),
        (7, 14), (7, 28), (8, 11), (8, 25),
        (9, 8), (9, 22), (10, 6), (10, 20),
        (11, 3), (11, 10), (11, 17), (11, 24),
        (11, 27), (11, 30), (11, 19), (11, 21),
        (12, 4), (12, 8),
    ]
    statuses = (["закрыта"] * 12 + ["загружена"] * 6 +
                ["допущена"] * 6 + ["на проверке"] * 2 +
                ["отклонена"] * 2 + ["зарегистрирована"] * 2)
    for i, ((m, d), status) in enumerate(zip(month_day, statuses), start=1):
        accepted = date(year, m, d)
        shipper = COUNTERPARTIES[(i - 1) % 6]
        consignee = COUNTERPARTIES[6 + (i - 1) % 4]
        carrier = COUNTERPARTIES[10 + (i - 1) % 2]
        # индексы в таблице counterparty: 1..12
        shipper_id = (i - 1) % 6 + 1
        consignee_id = 7 + (i - 1) % 4
        carrier_id = 11 + (i - 1) % 2
        item_count = 1 + (i % 3)
        items = []
        for j in range(item_count):
            un = UNS[(i * 3 + j * 7) % len(UNS)]
            places = 1 + (i + j) % 8
            gross = round(places * (12 + (i * 5 + j * 11) % 80) + 2.5, 1)
            net = round(gross * 0.82, 1)
            items.append({
                "un_code": un[0],
                "places": places,
                "gross": gross,
                "net": net,
                "packing": PACKING[(i + j) % len(PACKING)],
                "pg": un[3],
                "marking": 1 if not (status in ("отклонена",) and j == 0) else 0,
                "labels": 1 if not (status in ("отклонена",) and j == 0) else 0,
                "location": "IZ" if un[2] in ("1", "6.2", "7") else
                            ("HL" if un[2] in ("4.2",) else
                             ("S2" if un[2] in ("2.1", "2.2", "2.3", "4.1", "4.3", "5.1", "5.2") else "S1")),
            })
        total_places = sum(x["places"] for x in items)
        total_weight = round(sum(x["gross"] for x in items), 1)
        shipments.append({
            "idx": i,
            "number": f"ПГ-2026-{i:03d}",
            "awb": f"123-45678{i:03d}",
            "accepted": accepted,
            "flight": FLIGHTS[i % len(FLIGHTS)],
            "destination": DESTINATIONS[i % len(DESTINATIONS)],
            "shipper_id": shipper_id,
            "consignee_id": consignee_id,
            "carrier_id": carrier_id,
            "location": "P2" if status in ("загружена", "закрыта") else "P1",
            "total_places": total_places,
            "total_weight": total_weight,
            "status": status,
            "items": items,
        })
    return shipments


def build_seed():
    shipments = build_shipments()
    lines = []
    add = lines.append
    add("-- Демонстрационные данные АРМ инспектора по опасным грузам")
    add("-- Данные вымышленные и предназначены для учебной демонстрации.")
    add("PRAGMA foreign_keys = ON;")
    add("")

    add("-- Классы опасности")
    for row in CLASSES:
        add("INSERT INTO dg_class (id, code, name, description, color) VALUES ("
            f"{row[0]}, {q(row[1])}, {q(row[2])}, {q(row[3])}, {q(row[4])});")
    add("")

    add("-- Номера ООН")
    for un_code, name, cls, pg, sp, erg, forbidden in UNS:
        add("INSERT INTO un_number (un_code, proper_name, class_id, packing_group, "
            "special_provisions, erg_code, air_forbidden, notes) VALUES ("
            f"{q(un_code)}, {q(name)}, {class_id_by_code(cls)}, {q(pg)}, "
            f"{q(sp)}, {q(erg)}, {forbidden}, '');")
    add("")

    add("-- Места хранения")
    for row in LOCATIONS:
        add("INSERT INTO location (code, name, kind, temperature, capacity_kg, "
            "allowed_classes, notes) VALUES ("
            f"{q(row[0])}, {q(row[1])}, {q(row[2])}, {q(row[3])}, "
            f"{row[4]}, {q(row[5])}, '');")
    add("")

    add("-- Контрагенты")
    for row in COUNTERPARTIES:
        add("INSERT INTO counterparty (name, kind, country, city, address, contact, "
            "permit_no) VALUES ("
            f"{q(row[0])}, {q(row[1])}, {q(row[2])}, {q(row[3])}, {q(row[4])}, "
            f"{q(row[5])}, {q(row[6])});")
    add("")

    add("-- Сотрудники")
    for row in STAFF:
        add("INSERT INTO staff (full_name, position, department, dg_categories, "
            "hired_at, active) VALUES ("
            f"{q(row[0])}, {q(row[1])}, {q(row[2])}, {q(row[3])}, {q(row[4])}, {row[5]});")
    add("")

    add("-- Обучение персонала")
    for row in TRAINING:
        add("INSERT INTO training (staff_id, program, completed_at, valid_until, "
            "result, certificate_no) VALUES ("
            f"{row[0]}, {q(row[1])}, {q(row[2])}, {q(row[3])}, {q(row[4])}, {q(row[5])});")
    add("")

    add("-- Пункты чек-листа")
    for row in CHECK_ITEMS:
        add("INSERT INTO check_item (code, category, text, reference, critical) VALUES ("
            f"{q(row[0])}, {q(row[1])}, {q(row[2])}, {q(row[3])}, {row[4]});")
    add("")

    add("-- Партии груза")
    for s in shipments:
        accepted = s["accepted"].isoformat()
        created = f"{accepted} 08:15:00"
        add("INSERT INTO shipment (number, awb_no, accepted_at, flight_no, destination, "
            "shipper_id, consignee_id, carrier_id, location_id, total_places, "
            "total_weight_kg, status, notes, created_at, updated_at) VALUES ("
            f"{q(s['number'])}, {q(s['awb'])}, {q(accepted)}, {q(s['flight'])}, "
            f"{q(s['destination'])}, {s['shipper_id']}, {s['consignee_id']}, "
            f"{s['carrier_id']}, (SELECT id FROM location WHERE code = {q(s['location'])}), "
            f"{s['total_places']}, {s['total_weight']}, {q(s['status'])}, '', "
            f"{q(created)}, {q(created)});")
    add("")

    add("-- Декларации грузоотправителя")
    for s in shipments:
        status = "проверена" if s["status"] not in ("зарегистрирована", "отклонена") else (
            "отклонена" if s["status"] == "отклонена" else "не проверена")
        verified = 0 if status == "не проверена" else 1
        verified_by = "NULL" if not verified else str(1 + s["idx"] % 6)
        verified_at = "NULL" if not verified else q((s["accepted"] + timedelta(days=1)).isoformat())
        add("INSERT INTO declaration (shipment_id, number, signed_at, verified, "
            "verified_by, verified_at, status, notes) VALUES ("
            f"(SELECT id FROM shipment WHERE number = {q(s['number'])}), "
            f"{q('ДГ-2026-' + str(s['idx']).zfill(3))}, {q(s['accepted'].isoformat())}, "
            f"{verified}, {verified_by}, {verified_at}, {q(status)}, '');")
    add("")

    add("-- Грузовые места")
    for s in shipments:
        for j, item in enumerate(s["items"], start=1):
            add("INSERT INTO dg_item (shipment_id, un_id, places, gross_weight_kg, "
                "net_weight_kg, packing_type, packing_group, marking_ok, labels_ok, "
                "emergency_card, location_id, status, notes) VALUES ("
                f"(SELECT id FROM shipment WHERE number = {q(s['number'])}), "
                f"{un_id_by_code(item['un_code'])}, {item['places']}, {item['gross']}, "
                f"{item['net']}, {q(item['packing'])}, {q(item['pg'])}, "
                f"{item['marking']}, {item['labels']}, {q('АК-' + s['number'][-3:] + '-' + str(j))}, "
                f"(SELECT id FROM location WHERE code = {q(item['location'])}), "
                f"{q('допущен' if s['status'] in ('допущена','загружена','закрыта') else ('отклонен' if s['status']=='отклонена' else 'ожидает'))}, '');")
    add("")

    # Проверки
    add("-- Проверки")
    inspection_rows = []
    for s in shipments:
        if s["status"] == "зарегистрирована":
            continue
        if s["status"] == "на проверке":
            kind = "физическая"
            started = s["accepted"] + timedelta(days=1)
            finished = None
            result = "не завершена"
        elif s["status"] == "отклонена":
            kind = "физическая"
            started = s["accepted"] + timedelta(days=1)
            finished = started + timedelta(hours=2)
            result = "не соответствует"
        else:
            kind = "документарная" if s["idx"] % 3 == 0 else "физическая"
            started = s["accepted"] + timedelta(days=1)
            finished = started + timedelta(hours=2)
            result = "замечания" if s["idx"] % 5 == 0 else "соответствует"
        inspector = 1 + (s["idx"] + 1) % 6
        start_text = f"{started.isoformat()} 09:00:00"
        finish_text = "NULL" if finished is None else q(f"{finished.isoformat()} 11:00:00")
        add("INSERT INTO inspection (shipment_id, inspector_id, kind, started_at, "
            "finished_at, result, notes) VALUES ("
            f"(SELECT id FROM shipment WHERE number = {q(s['number'])}), "
            f"{inspector}, {q(kind)}, {q(start_text)}, {finish_text}, {q(result)}, '');")
        inspection_rows.append({"shipment": s, "result": result, "inspector": inspector,
                                "started": started, "finished": finished})
    add("")

    # Результаты проверок
    add("-- Результаты проверок по пунктам чек-листа")
    failed_checks = []
    for k, ins in enumerate(inspection_rows, start=1):
        s = ins["shipment"]
        for ci, item in enumerate(CHECK_ITEMS, start=1):
            code = item[0]
            relevant = True
            if code == "D04":
                relevant = any(x["un_code"] in ("UN2911", "UN3332") for x in s["items"])
            if code == "M03":
                relevant = any(x["un_code"] in ("UN3480", "UN3481", "UN3090", "UN3091")
                               for x in s["items"])
            if not relevant:
                result = "не применимо"
            elif ins["result"] == "не завершена":
                result = "соответствует" if (k + ci) % 4 else "не соответствует"
            elif ins["result"] == "не соответствует":
                result = "не соответствует" if ci in (1, 5, 6, 11) else "соответствует"
            elif ins["result"] == "замечания":
                result = "не соответствует" if ci in (6, 11) else "соответствует"
            else:
                result = "соответствует"
            comment = ""
            if result == "не соответствует":
                comment = "Выявлено при проверке, требуется устранение."
                failed_checks.append((k, ci, ins))
            add("INSERT INTO inspection_check (inspection_id, check_item_id, result, "
                "comment) VALUES ("
                f"{k}, {ci}, {q(result)}, {q(comment)});")
    add("")

    # Корректировка автоматически созданных нарушений
    add("-- Уточнение нарушений, созданных триггером")
    for k, ci, ins in failed_checks:
        s = ins["shipment"]
        due = ins["started"] + timedelta(days=10)
        severity = "критическое" if CHECK_ITEMS[ci - 1][4] == 1 else "существенное"
        if s["status"] == "закрыта":
            status = "устранено"
            resolved = (ins["started"] + timedelta(days=4)).isoformat()
            resolution = "Недостаток устранён, партия допущена к перевозке."
        elif s["status"] in ("загружена", "допущена") and severity == "критическое":
            status = "устранено"
            resolved = (ins["started"] + timedelta(days=4)).isoformat()
            resolution = "Недостаток устранён до загрузки партии."
        elif s["status"] in ("загружена", "допущена"):
            status = "открыто"
            resolved = "NULL"
            resolution = "''"
        elif s["status"] == "отклонена":
            status = "открыто"
            resolved = "NULL"
            resolution = "''"
        else:
            status = "просрочено" if due < date(2026, 12, 13) else "открыто"
            resolved = "NULL"
            resolution = "''"
        add("UPDATE violation SET severity = " + q(severity) +
            ", due_date = " + q(due.isoformat()) +
            ", status = " + q(status) +
            ", resolved_at = " + (q(resolved) if resolved != "NULL" else "NULL") +
            ", resolution = " + q(resolution if resolution != "''" else "") +
            " WHERE inspection_id = " + str(k) + " AND check_item_id = " + str(ci) + ";")
    add("")

    # История статусов
    add("-- История статусов партий (формируется вручную для демонстрации)")
    add("DELETE FROM shipment_status_history;")
    for s in shipments:
        hist = []
        accepted = s["accepted"]
        hist.append((None, "зарегистрирована", accepted, "Регистрация партии"))
        if s["status"] != "зарегистрирована":
            hist.append(("зарегистрирована", "на проверке",
                         accepted + timedelta(days=1), "Передано на проверку"))
        if s["status"] in ("допущена", "загружена", "закрыта"):
            hist.append(("на проверке", "допущена",
                         accepted + timedelta(days=2), "Проверка завершена"))
        if s["status"] in ("загружена", "закрыта"):
            hist.append(("допущена", "загружена",
                         accepted + timedelta(days=3), "Погружено на борт"))
        if s["status"] == "закрыта":
            hist.append(("загружена", "закрыта",
                         accepted + timedelta(days=4), "Рейс выполнен"))
        if s["status"] == "отклонена":
            hist.append(("на проверке", "отклонена",
                         accepted + timedelta(days=2), "Выявлены критические нарушения"))
        for old, new, dt, comment in hist:
            add("INSERT INTO shipment_status_history (shipment_id, old_status, "
                "new_status, changed_by, changed_at, comment) VALUES ("
                f"(SELECT id FROM shipment WHERE number = {q(s['number'])}), "
                f"{q(old) if old else 'NULL'}, {q(new)}, {q('система')}, "
                f"{q(dt.isoformat() + ' 10:00:00')}, {q(comment)});")
    add("")

    # Инциденты
    add("-- Инциденты")
    incidents = [
        (2, "2026-02-10", "повреждение упаковки", "P1", "При разгрузке повреждена картонная коробка, целостность внутренней упаковки сохранена.", "Партия задержана, упаковка заменена.", 0, 1250.0, "закрыт"),
        (5, "2026-03-11", "нарушение маркировки", "P1", "На одном месте отсутствовал знак опасности класса 8.", "Знак нанесён, проведён повторный инструктаж.", 0, 0.0, "закрыт"),
        (9, "2026-05-13", "утечка", "S1", "Незначительная утечка растворителя из-под крышки барабана.", "Пятно обработано сорбентом, груз переупакован.", 0, 3400.0, "закрыт"),
        (14, "2026-08-12", "прочее", "S2", "Сработала сигнализация датчика температуры на складе.", "Причина - неисправность датчика, груз не пострадал.", 0, 800.0, "закрыт"),
        (19, "2026-10-07", "повреждение упаковки", "P2", "При погрузке обнаружена деформация деревянного ящика.", "Груз переупакован, рейс задержан на 40 минут.", 0, 2100.0, "закрыт"),
        (22, "2026-11-11", "нарушение маркировки", "P1", "Не указано надлежащее отгрузочное наименование на авианакладной.", "Документы исправлены, партия допущена.", 0, 0.0, "закрыт"),
        (26, "2026-11-28", "утечка", "S1", "Утечка коррозионной жидкости при перемещении барабана.", "Место нейтрализовано, сотрудник в средствах защиты.", 0, 5600.0, "расследуется"),
        (27, "2026-11-20", "отказ в перевозке", "P1", "Перевозчик отказал в приёме партии из-за несоответствия упаковки.", "Партия возвращена отправителю.", 0, 1500.0, "расследуется"),
        (28, "2026-11-22", "возгорание", "P2", "Задымление в районе площадки загрузки, источник не установлен.", "Очаг локализован, пострадавших нет.", 0, 12000.0, "расследуется"),
        (30, "2026-12-09", "прочее", "P1", "Обнаружено расхождение массы брутто с декларацией на 3,2 кг.", "Партия направлена на повторное взвешивание.", 0, 0.0, "расследуется"),
    ]
    for sid, occurred, kind, loc, desc, consequences, injured, damage, status in incidents:
        number = f"ПГ-2026-{sid:03d}"
        closed = "NULL" if status != "закрыт" else q("2026-12-01")
        add("INSERT INTO incident (shipment_id, occurred_at, kind, location_id, "
            "description, consequences, injured, damage_rub, status, closed_at, notes) VALUES ("
            f"(SELECT id FROM shipment WHERE number = {q(number)}), {q(occurred + ' 14:30:00')}, "
            f"{q(kind)}, (SELECT id FROM location WHERE code = {q(loc)}), {q(desc)}, "
            f"{q(consequences)}, {injured}, {damage}, {q(status)}, {closed}, '');")
    add("")
    add("-- Обновление итоговых показателей партий")
    add("UPDATE shipment SET total_places = (SELECT COALESCE(SUM(places), 0) "
        "FROM dg_item WHERE shipment_id = shipment.id), "
        "total_weight_kg = (SELECT COALESCE(SUM(gross_weight_kg), 0) "
        "FROM dg_item WHERE shipment_id = shipment.id);")
    add("")
    return "\n".join(lines)


def main():
    sql = build_seed()
    SEED.write_text(sql, encoding="utf-8")
    print("seed.sql:", len(sql), "bytes")

    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    for suffix in ("", "-wal", "-shm"):
        p = Path(str(DB_PATH) + suffix)
        if p.exists():
            p.unlink()
    conn = sqlite3.connect(DB_PATH)
    try:
        conn.executescript(SCHEMA.read_text(encoding="utf-8"))
        conn.executescript(sql)
        conn.execute("PRAGMA user_version = 1")
        conn.commit()
        print("database:", DB_PATH)
        for table in ("dg_class", "un_number", "location", "counterparty", "staff",
                      "training", "shipment", "declaration", "dg_item", "check_item",
                      "inspection", "inspection_check", "violation", "incident",
                      "shipment_status_history"):
            count = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
            print(f"  {table}: {count}")
        print("  violations open:",
              conn.execute("SELECT COUNT(*) FROM violation WHERE status IN ('открыто','просрочено')").fetchone()[0])
    finally:
        conn.close()


if __name__ == "__main__":
    main()
