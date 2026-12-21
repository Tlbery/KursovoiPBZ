-- Схема базы данных АРМ инспектора по опасным грузам
-- СУБД: SQLite 3
PRAGMA foreign_keys = ON;

DROP VIEW IF EXISTS v_training_status;
DROP VIEW IF EXISTS v_open_violations;
DROP VIEW IF EXISTS v_inspection_summary;
DROP VIEW IF EXISTS v_item_details;
DROP VIEW IF EXISTS v_shipment_summary;

DROP TABLE IF EXISTS shipment_status_history;
DROP TABLE IF EXISTS incident;
DROP TABLE IF EXISTS violation;
DROP TABLE IF EXISTS inspection_check;
DROP TABLE IF EXISTS inspection;
DROP TABLE IF EXISTS check_item;
DROP TABLE IF EXISTS dg_item;
DROP TABLE IF EXISTS declaration;
DROP TABLE IF EXISTS training;
DROP TABLE IF EXISTS staff;
DROP TABLE IF EXISTS shipment;
DROP TABLE IF EXISTS counterparty;
DROP TABLE IF EXISTS location;
DROP TABLE IF EXISTS un_number;
DROP TABLE IF EXISTS dg_class;

-- Классы и подклассы опасности
CREATE TABLE dg_class (
    id          INTEGER PRIMARY KEY,
    code        TEXT NOT NULL UNIQUE,
    name        TEXT NOT NULL,
    description TEXT NOT NULL,
    color       TEXT NOT NULL DEFAULT '#000000'
);

-- Номера ООН и proper shipping name
CREATE TABLE un_number (
    id                INTEGER PRIMARY KEY AUTOINCREMENT,
    un_code           TEXT NOT NULL UNIQUE,
    proper_name       TEXT NOT NULL,
    class_id          INTEGER NOT NULL
                      REFERENCES dg_class(id)
                      ON UPDATE CASCADE ON DELETE RESTRICT,
    packing_group     TEXT NOT NULL
                      CHECK (packing_group IN ('I', 'II', 'III', '-')),
    special_provisions TEXT NOT NULL DEFAULT '',
    erg_code          TEXT NOT NULL DEFAULT '',
    air_forbidden     INTEGER NOT NULL DEFAULT 0
                      CHECK (air_forbidden IN (0, 1)),
    notes             TEXT NOT NULL DEFAULT ''
);
CREATE INDEX idx_un_number_class ON un_number(class_id);

-- Места хранения и обработки
CREATE TABLE location (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    code         TEXT NOT NULL UNIQUE,
    name         TEXT NOT NULL,
    kind         TEXT NOT NULL
                 CHECK (kind IN ('склад', 'площадка', 'изолятор', 'холодильник')),
    temperature  TEXT NOT NULL DEFAULT 'обычный',
    capacity_kg  REAL NOT NULL CHECK (capacity_kg > 0),
    allowed_classes TEXT NOT NULL DEFAULT '',
    notes        TEXT NOT NULL DEFAULT ''
);

-- Контрагенты: отправители, получатели, перевозчики
CREATE TABLE counterparty (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    name      TEXT NOT NULL,
    kind      TEXT NOT NULL
              CHECK (kind IN ('отправитель', 'получатель', 'перевозчик')),
    country   TEXT NOT NULL,
    city      TEXT NOT NULL,
    address   TEXT NOT NULL DEFAULT '',
    contact   TEXT NOT NULL DEFAULT '',
    permit_no TEXT NOT NULL DEFAULT '',
    UNIQUE (name, kind)
);

-- Сотрудники службы опасных грузов
CREATE TABLE staff (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name   TEXT NOT NULL,
    position    TEXT NOT NULL,
    department  TEXT NOT NULL DEFAULT 'Служба опасных грузов',
    dg_categories TEXT NOT NULL DEFAULT '',
    hired_at    TEXT NOT NULL,
    active      INTEGER NOT NULL DEFAULT 1
                CHECK (active IN (0, 1))
);

-- Обучение и допуски персонала
CREATE TABLE training (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    staff_id       INTEGER NOT NULL
                   REFERENCES staff(id)
                   ON UPDATE CASCADE ON DELETE CASCADE,
    program        TEXT NOT NULL,
    completed_at   TEXT NOT NULL,
    valid_until    TEXT NOT NULL,
    result         TEXT NOT NULL CHECK (result IN ('сдано', 'не сдано')),
    certificate_no TEXT NOT NULL DEFAULT '',
    CHECK (valid_until > completed_at)
);
CREATE INDEX idx_training_staff ON training(staff_id);
CREATE INDEX idx_training_valid ON training(valid_until);

-- Партия опасного груза
CREATE TABLE shipment (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    number         TEXT NOT NULL UNIQUE,
    awb_no         TEXT NOT NULL UNIQUE,
    accepted_at    TEXT NOT NULL,
    flight_no      TEXT NOT NULL,
    destination    TEXT NOT NULL,
    shipper_id     INTEGER NOT NULL
                   REFERENCES counterparty(id)
                   ON UPDATE CASCADE ON DELETE RESTRICT,
    consignee_id   INTEGER NOT NULL
                   REFERENCES counterparty(id)
                   ON UPDATE CASCADE ON DELETE RESTRICT,
    carrier_id     INTEGER NOT NULL
                   REFERENCES counterparty(id)
                   ON UPDATE CASCADE ON DELETE RESTRICT,
    location_id    INTEGER
                   REFERENCES location(id)
                   ON UPDATE CASCADE ON DELETE SET NULL,
    total_places   INTEGER NOT NULL DEFAULT 0
                   CHECK (total_places >= 0),
    total_weight_kg REAL NOT NULL DEFAULT 0
                   CHECK (total_weight_kg >= 0),
    status         TEXT NOT NULL DEFAULT 'зарегистрирована'
                   CHECK (status IN ('зарегистрирована', 'на проверке',
                                     'допущена', 'загружена',
                                     'отклонена', 'закрыта')),
    notes          TEXT NOT NULL DEFAULT '',
    created_at     TEXT NOT NULL,
    updated_at     TEXT NOT NULL,
    CHECK (accepted_at GLOB
           '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]')
);
CREATE INDEX idx_shipment_status_date ON shipment(status, accepted_at);
CREATE INDEX idx_shipment_flight ON shipment(flight_no);

-- Декларация грузоотправителя
CREATE TABLE declaration (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    shipment_id INTEGER NOT NULL UNIQUE
                REFERENCES shipment(id)
                ON UPDATE CASCADE ON DELETE CASCADE,
    number      TEXT NOT NULL UNIQUE,
    signed_at   TEXT NOT NULL,
    verified    INTEGER NOT NULL DEFAULT 0
                CHECK (verified IN (0, 1)),
    verified_by INTEGER
                REFERENCES staff(id)
                ON UPDATE CASCADE ON DELETE SET NULL,
    verified_at TEXT,
    status      TEXT NOT NULL DEFAULT 'не проверена'
                CHECK (status IN ('не проверена', 'проверена', 'отклонена')),
    notes       TEXT NOT NULL DEFAULT ''
);

-- Опасный груз в составе партии
CREATE TABLE dg_item (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    shipment_id      INTEGER NOT NULL
                     REFERENCES shipment(id)
                     ON UPDATE CASCADE ON DELETE CASCADE,
    un_id            INTEGER NOT NULL
                     REFERENCES un_number(id)
                     ON UPDATE CASCADE ON DELETE RESTRICT,
    places           INTEGER NOT NULL CHECK (places > 0),
    gross_weight_kg  REAL NOT NULL CHECK (gross_weight_kg > 0),
    net_weight_kg    REAL NOT NULL CHECK (net_weight_kg > 0),
    packing_type     TEXT NOT NULL,
    packing_group    TEXT NOT NULL
                     CHECK (packing_group IN ('I', 'II', 'III', '-')),
    marking_ok       INTEGER NOT NULL DEFAULT 0
                     CHECK (marking_ok IN (0, 1)),
    labels_ok        INTEGER NOT NULL DEFAULT 0
                     CHECK (labels_ok IN (0, 1)),
    emergency_card   TEXT NOT NULL DEFAULT '',
    location_id      INTEGER
                     REFERENCES location(id)
                     ON UPDATE CASCADE ON DELETE SET NULL,
    status           TEXT NOT NULL DEFAULT 'ожидает'
                     CHECK (status IN ('ожидает', 'допущен', 'отклонен')),
    notes            TEXT NOT NULL DEFAULT '',
    CHECK (net_weight_kg <= gross_weight_kg),
    UNIQUE (shipment_id, un_id, packing_group)
);
CREATE INDEX idx_dg_item_shipment ON dg_item(shipment_id);
CREATE INDEX idx_dg_item_un ON dg_item(un_id);

-- Пункты чек-листа проверки
CREATE TABLE check_item (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    code      TEXT NOT NULL UNIQUE,
    category  TEXT NOT NULL
              CHECK (category IN ('документы', 'упаковка', 'маркировка',
                                  'совместимость', 'крепление', 'экипаж')),
    text      TEXT NOT NULL,
    reference TEXT NOT NULL DEFAULT '',
    critical  INTEGER NOT NULL DEFAULT 0
              CHECK (critical IN (0, 1))
);

-- Проверка партии
CREATE TABLE inspection (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    shipment_id  INTEGER NOT NULL
                 REFERENCES shipment(id)
                 ON UPDATE CASCADE ON DELETE CASCADE,
    inspector_id INTEGER NOT NULL
                 REFERENCES staff(id)
                 ON UPDATE CASCADE ON DELETE RESTRICT,
    kind         TEXT NOT NULL
                 CHECK (kind IN ('документарная', 'физическая',
                                 'выборочная', 'повторная')),
    started_at   TEXT NOT NULL,
    finished_at  TEXT,
    result       TEXT NOT NULL DEFAULT 'не завершена'
                 CHECK (result IN ('не завершена', 'соответствует',
                                   'замечания', 'не соответствует')),
    notes        TEXT NOT NULL DEFAULT '',
    CHECK (finished_at IS NULL OR finished_at >= started_at)
);
CREATE INDEX idx_inspection_shipment ON inspection(shipment_id);
CREATE INDEX idx_inspection_date ON inspection(started_at);

-- Результаты проверки по пунктам чек-листа
CREATE TABLE inspection_check (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    inspection_id INTEGER NOT NULL
                  REFERENCES inspection(id)
                  ON UPDATE CASCADE ON DELETE CASCADE,
    check_item_id INTEGER NOT NULL
                  REFERENCES check_item(id)
                  ON UPDATE CASCADE ON DELETE RESTRICT,
    result        TEXT NOT NULL
                  CHECK (result IN ('соответствует', 'не соответствует',
                                    'не применимо')),
    comment       TEXT NOT NULL DEFAULT '',
    UNIQUE (inspection_id, check_item_id)
);
CREATE INDEX idx_inspection_check_inspection
    ON inspection_check(inspection_id);

-- Нарушения, выявленные при проверке
CREATE TABLE violation (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    inspection_id INTEGER NOT NULL
                  REFERENCES inspection(id)
                  ON UPDATE CASCADE ON DELETE CASCADE,
    check_item_id INTEGER NOT NULL
                  REFERENCES check_item(id)
                  ON UPDATE CASCADE ON DELETE RESTRICT,
    severity      TEXT NOT NULL
                  CHECK (severity IN ('критическое', 'существенное',
                                      'незначительное')),
    description   TEXT NOT NULL,
    requirement   TEXT NOT NULL DEFAULT '',
    due_date      TEXT NOT NULL,
    status        TEXT NOT NULL DEFAULT 'открыто'
                  CHECK (status IN ('открыто', 'устранено',
                                    'просрочено', 'отменено')),
    resolved_at   TEXT,
    resolution    TEXT NOT NULL DEFAULT '',
    UNIQUE (inspection_id, check_item_id)
);
CREATE INDEX idx_violation_status_due ON violation(status, due_date);

-- Инциденты при обращении с опасными грузами
CREATE TABLE incident (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    shipment_id  INTEGER
                 REFERENCES shipment(id)
                 ON UPDATE CASCADE ON DELETE SET NULL,
    occurred_at  TEXT NOT NULL,
    kind         TEXT NOT NULL
                 CHECK (kind IN ('утечка', 'повреждение упаковки',
                                 'нарушение маркировки', 'возгорание',
                                 'отказ в перевозке', 'прочее')),
    location_id  INTEGER
                 REFERENCES location(id)
                 ON UPDATE CASCADE ON DELETE SET NULL,
    description  TEXT NOT NULL,
    consequences TEXT NOT NULL DEFAULT '',
    injured      INTEGER NOT NULL DEFAULT 0 CHECK (injured >= 0),
    damage_rub   REAL NOT NULL DEFAULT 0 CHECK (damage_rub >= 0),
    status       TEXT NOT NULL DEFAULT 'расследуется'
                 CHECK (status IN ('расследуется', 'закрыт')),
    closed_at    TEXT,
    notes        TEXT NOT NULL DEFAULT ''
);
CREATE INDEX idx_incident_date ON incident(occurred_at);

-- История статусов партии
CREATE TABLE shipment_status_history (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    shipment_id INTEGER NOT NULL
                REFERENCES shipment(id)
                ON UPDATE CASCADE ON DELETE CASCADE,
    old_status  TEXT,
    new_status  TEXT NOT NULL,
    changed_by  TEXT NOT NULL DEFAULT 'система',
    changed_at  TEXT NOT NULL,
    comment     TEXT NOT NULL DEFAULT ''
);
CREATE INDEX idx_history_shipment
    ON shipment_status_history(shipment_id, changed_at);

-- Представление: сводка по партии
CREATE VIEW v_shipment_summary AS
SELECT s.id,
       s.number,
       s.awb_no,
       s.accepted_at,
       s.flight_no,
       s.destination,
       s.status,
       s.total_places,
       s.total_weight_kg,
       s.notes,
       sh.name AS shipper,
       co.name AS consignee,
       ca.name AS carrier,
       l.code  AS location_code,
       COUNT(DISTINCT i.id)   AS item_count,
       COUNT(DISTINCT ins.id) AS inspection_count,
       COUNT(DISTINCT v.id)   AS violation_count,
       COALESCE(MAX(c.id), 0) AS max_class_id,
       COALESCE(MAX(c.code), '-') AS max_class_code,
       (SELECT x.result
          FROM inspection x
         WHERE x.shipment_id = s.id
         ORDER BY x.started_at DESC
         LIMIT 1) AS last_result
  FROM shipment s
  JOIN counterparty sh ON sh.id = s.shipper_id
  JOIN counterparty co ON co.id = s.consignee_id
  JOIN counterparty ca ON ca.id = s.carrier_id
  LEFT JOIN location l ON l.id = s.location_id
  LEFT JOIN dg_item i ON i.shipment_id = s.id
  LEFT JOIN un_number u ON u.id = i.un_id
  LEFT JOIN dg_class c ON c.id = u.class_id
  LEFT JOIN inspection ins ON ins.shipment_id = s.id
  LEFT JOIN violation v ON v.inspection_id = ins.id
                        AND v.status IN ('открыто', 'просрочено')
 GROUP BY s.id;

-- Представление: подробности по грузовым местам
CREATE VIEW v_item_details AS
SELECT i.id,
       i.shipment_id,
       s.number AS shipment_number,
       u.un_code,
       u.proper_name,
       c.code AS class_code,
       c.name AS class_name,
       i.packing_group,
       i.places,
       i.gross_weight_kg,
       i.net_weight_kg,
       i.packing_type,
       i.marking_ok,
       i.labels_ok,
       i.status,
       l.code AS location_code,
       i.emergency_card,
       i.notes
  FROM dg_item i
  JOIN shipment s ON s.id = i.shipment_id
  JOIN un_number u ON u.id = i.un_id
  JOIN dg_class c ON c.id = u.class_id
  LEFT JOIN location l ON l.id = i.location_id;

-- Представление: сводка по проверкам
CREATE VIEW v_inspection_summary AS
SELECT ins.id,
       ins.shipment_id,
       s.number AS shipment_number,
       st.full_name AS inspector,
       ins.kind,
       ins.started_at,
       ins.finished_at,
       ins.result,
       ins.notes,
       COUNT(DISTINCT ic.id) AS checks_total,
       COUNT(DISTINCT CASE WHEN ic.result = 'не соответствует'
                           THEN ic.id END) AS checks_failed,
       COUNT(DISTINCT v.id) AS violations
  FROM inspection ins
  JOIN shipment s ON s.id = ins.shipment_id
  JOIN staff st ON st.id = ins.inspector_id
  LEFT JOIN inspection_check ic ON ic.inspection_id = ins.id
  LEFT JOIN violation v ON v.inspection_id = ins.id
 GROUP BY ins.id;

-- Представление: открытые и просроченные нарушения
CREATE VIEW v_open_violations AS
SELECT v.id,
       v.inspection_id,
       ins.shipment_id,
       s.number AS shipment_number,
       v.severity,
       v.description,
       v.due_date,
       v.status,
       CAST(julianday('now','localtime') - julianday(v.due_date) AS INTEGER)
           AS days_overdue,
       ci.code AS check_code,
       ci.text AS check_text,
       st.full_name AS inspector
  FROM violation v
  JOIN inspection ins ON ins.id = v.inspection_id
  JOIN shipment s ON s.id = ins.shipment_id
  JOIN check_item ci ON ci.id = v.check_item_id
  JOIN staff st ON st.id = ins.inspector_id
 WHERE v.status IN ('открыто', 'просрочено');

-- Представление: состояние обучения персонала
CREATE VIEW v_training_status AS
SELECT t.id,
       st.full_name,
       st.position,
       t.program,
       t.completed_at,
       t.valid_until,
       CAST(julianday(t.valid_until) - julianday('now','localtime') AS INTEGER)
           AS days_left,
       CASE
           WHEN date(t.valid_until) < date('now','localtime') THEN 'просрочено'
           WHEN julianday(t.valid_until) - julianday('now','localtime') <= 60
               THEN 'истекает'
           ELSE 'действует'
       END AS state
  FROM training t
  JOIN staff st ON st.id = t.staff_id;

-- Триггер: начальная запись истории при регистрации партии
CREATE TRIGGER trg_shipment_history_insert
AFTER INSERT ON shipment
BEGIN
    INSERT INTO shipment_status_history
        (shipment_id, old_status, new_status, changed_by, changed_at, comment)
    VALUES (NEW.id, NULL, NEW.status, 'система', datetime('now','localtime'),
            'Регистрация партии');
END;

-- Триггер: запись истории при изменении статуса
CREATE TRIGGER trg_shipment_history_update
AFTER UPDATE OF status ON shipment
WHEN OLD.status <> NEW.status
BEGIN
    INSERT INTO shipment_status_history
        (shipment_id, old_status, new_status, changed_by, changed_at, comment)
    VALUES (NEW.id, OLD.status, NEW.status, 'система', datetime('now','localtime'),
            'Изменение статуса');
END;

-- Триггер: допустимые переходы статусов
CREATE TRIGGER trg_shipment_status_transition
BEFORE UPDATE OF status ON shipment
WHEN OLD.status <> NEW.status
     AND NOT (
         (OLD.status = 'зарегистрирована'
          AND NEW.status IN ('на проверке', 'отклонена'))
      OR (OLD.status = 'на проверке'
          AND NEW.status IN ('допущена', 'отклонена'))
      OR (OLD.status = 'допущена'
          AND NEW.status IN ('загружена', 'отклонена'))
      OR (OLD.status = 'загружена' AND NEW.status = 'закрыта')
     )
BEGIN
    SELECT RAISE(ABORT, 'Недопустимый переход статуса партии');
END;

-- Триггер: запрет удаления допущенной партии
CREATE TRIGGER trg_shipment_delete_guard
BEFORE DELETE ON shipment
WHEN OLD.status IN ('допущена', 'загружена', 'закрыта')
BEGIN
    SELECT RAISE(ABORT, 'Нельзя удалить допущенную партию');
END;

-- Триггер: проверка типа грузоотправителя
CREATE TRIGGER trg_shipment_kind_insert
BEFORE INSERT ON shipment
BEGIN
    SELECT CASE
        WHEN (SELECT kind FROM counterparty WHERE id = NEW.shipper_id)
             <> 'отправитель'
        THEN RAISE(ABORT, 'Грузоотправитель имеет неверный тип')
    END;
    SELECT CASE
        WHEN (SELECT kind FROM counterparty WHERE id = NEW.consignee_id)
             <> 'получатель'
        THEN RAISE(ABORT, 'Грузополучатель имеет неверный тип')
    END;
    SELECT CASE
        WHEN (SELECT kind FROM counterparty WHERE id = NEW.carrier_id)
             <> 'перевозчик'
        THEN RAISE(ABORT, 'Перевозчик имеет неверный тип')
    END;
END;

-- Триггер: проверка типа контрагента при обновлении
CREATE TRIGGER trg_shipment_kind_update
BEFORE UPDATE OF shipper_id, consignee_id, carrier_id ON shipment
BEGIN
    SELECT CASE
        WHEN (SELECT kind FROM counterparty WHERE id = NEW.shipper_id)
             <> 'отправитель'
        THEN RAISE(ABORT, 'Грузоотправитель имеет неверный тип')
    END;
    SELECT CASE
        WHEN (SELECT kind FROM counterparty WHERE id = NEW.consignee_id)
             <> 'получатель'
        THEN RAISE(ABORT, 'Грузополучатель имеет неверный тип')
    END;
    SELECT CASE
        WHEN (SELECT kind FROM counterparty WHERE id = NEW.carrier_id)
             <> 'перевозчик'
        THEN RAISE(ABORT, 'Перевозчик имеет неверный тип')
    END;
END;

-- Триггер: автоматическое нарушение при отрицательном пункте
CREATE TRIGGER trg_check_violation_insert
AFTER INSERT ON inspection_check
WHEN NEW.result = 'не соответствует'
BEGIN
    INSERT OR IGNORE INTO violation
        (inspection_id, check_item_id, severity, description,
         requirement, due_date, status)
    SELECT NEW.inspection_id,
           NEW.check_item_id,
           CASE WHEN ci.critical = 1
                THEN 'критическое' ELSE 'существенное' END,
           'Не выполнено требование: ' || ci.text,
           ci.reference,
           date('now','localtime','+10 days'),
           'открыто'
      FROM check_item ci
     WHERE ci.id = NEW.check_item_id;
END;

-- Триггер: автоматическое нарушение при изменении пункта
CREATE TRIGGER trg_check_violation_update
AFTER UPDATE OF result ON inspection_check
WHEN NEW.result = 'не соответствует'
BEGIN
    INSERT OR IGNORE INTO violation
        (inspection_id, check_item_id, severity, description,
         requirement, due_date, status)
    SELECT NEW.inspection_id,
           NEW.check_item_id,
           CASE WHEN ci.critical = 1
                THEN 'критическое' ELSE 'существенное' END,
           'Не выполнено требование: ' || ci.text,
           ci.reference,
           date('now','localtime','+10 days'),
           'открыто'
      FROM check_item ci
     WHERE ci.id = NEW.check_item_id;
END;

-- Триггер: запрет изменения результата завершённой проверки
CREATE TRIGGER trg_inspection_result_guard
BEFORE UPDATE OF result ON inspection
WHEN OLD.result <> 'не завершена'
     AND NEW.result <> OLD.result
BEGIN
    SELECT RAISE(ABORT, 'Результат завершённой проверки изменить нельзя');
END;
