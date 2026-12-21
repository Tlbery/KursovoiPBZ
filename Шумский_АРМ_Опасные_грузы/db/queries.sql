-- 15 демонстрационных запросов к базе данных АРМ инспектора
-- по опасным грузам. Запросы Q1-Q9 и Q13-Q15 являются читающими.
-- Q10-Q12 выполняются в транзакции с откатом.

-- Q1. Партии за период с сортировкой по дате
SELECT number, accepted_at, flight_no, destination, status,
       total_places, total_weight_kg
  FROM shipment
 WHERE accepted_at BETWEEN '2026-01-01' AND '2026-12-31'
 ORDER BY accepted_at DESC, number DESC;

-- Q2. Поиск партии по номеру, накладной и отправителю
SELECT s.number, s.awb_no, s.accepted_at, c.name AS shipper,
       s.status, s.total_weight_kg
  FROM shipment s
  JOIN counterparty c ON c.id = s.shipper_id
 WHERE s.number LIKE '%027%'
    OR s.awb_no LIKE '%027%'
    OR c.name LIKE '%МедТех%'
 ORDER BY s.accepted_at DESC;

-- Q3. Грузовые места с номером ООН, классом и партией
SELECT s.number, u.un_code, u.proper_name,
       c.code AS class_code, i.places,
       i.gross_weight_kg, i.packing_group
  FROM dg_item i
  JOIN shipment s ON s.id = i.shipment_id
  JOIN un_number u ON u.id = i.un_id
  JOIN dg_class c ON c.id = u.class_id
 WHERE s.status IN ('допущена', 'загружена', 'закрыта')
   AND c.code IN ('3', '8', '9')
 ORDER BY s.number, u.un_code;

-- Q4. Проверки с инспектором и количеством нарушений
SELECT ins.id, s.number AS shipment, st.full_name AS inspector,
       ins.kind, ins.started_at, ins.result,
       COUNT(v.id) AS violations
  FROM inspection ins
  JOIN shipment s ON s.id = ins.shipment_id
  JOIN staff st ON st.id = ins.inspector_id
  LEFT JOIN violation v ON v.inspection_id = ins.id
 GROUP BY ins.id
 ORDER BY ins.started_at DESC;

-- Q5. Открытые нарушения с числом дней просрочки
SELECT shipment_number, check_code, severity, description,
       due_date, days_overdue, status
  FROM v_open_violations
 ORDER BY days_overdue DESC, due_date;

-- Q6. Сводка по классам опасности
SELECT c.code || ' - ' || c.name AS class_name,
       COUNT(DISTINCT s.id) AS shipments,
       COUNT(DISTINCT i.id) AS items,
       SUM(i.places) AS places,
       ROUND(SUM(i.gross_weight_kg), 1) AS weight,
       COUNT(DISTINCT v.id) AS violations
  FROM dg_item i
  JOIN un_number u ON u.id = i.un_id
  JOIN dg_class c ON c.id = u.class_id
  JOIN shipment s ON s.id = i.shipment_id
  LEFT JOIN inspection ins ON ins.shipment_id = s.id
  LEFT JOIN violation v ON v.inspection_id = ins.id
 GROUP BY c.id
 ORDER BY weight DESC;

-- Q7. Контрагенты с числом партий больше трёх
SELECT c.name, c.kind, COUNT(DISTINCT s.id) AS shipments
  FROM counterparty c
  JOIN shipment s ON s.shipper_id = c.id
                  OR s.consignee_id = c.id
                  OR s.carrier_id = c.id
 GROUP BY c.id
HAVING COUNT(DISTINCT s.id) > 3
 ORDER BY shipments DESC, c.name;

-- Q8. Помесячная сводка через общее табличное выражение
WITH monthly AS (
    SELECT substr(accepted_at, 1, 7) AS month,
           id, total_places, total_weight_kg
      FROM shipment
     WHERE accepted_at BETWEEN '2026-01-01' AND '2026-12-31'
)
SELECT month,
       COUNT(*) AS shipments,
       SUM(total_places) AS places,
       ROUND(SUM(total_weight_kg), 1) AS weight
  FROM monthly
 GROUP BY month
 ORDER BY month;

-- Q9. Партии без проверок
SELECT s.number, s.accepted_at, s.status
  FROM shipment s
 WHERE s.status IN ('зарегистрирована', 'на проверке')
   AND NOT EXISTS (
       SELECT 1 FROM inspection i
        WHERE i.shipment_id = s.id)
 ORDER BY s.accepted_at;

-- Q10. Добавление учебной партии (с откатом)
BEGIN;
INSERT INTO shipment
    (number, awb_no, accepted_at, flight_no, destination,
     shipper_id, consignee_id, carrier_id, location_id,
     total_places, total_weight_kg, status, notes,
     created_at, updated_at)
VALUES
    ('ПГ-2026-999', '123-99999999', '2026-12-13', 'B2 999', 'Москва',
     1, 7, 11, 1, 0, 0, 'зарегистрирована', 'Учебная партия',
     datetime('now'), datetime('now'));

-- Q11. Изменение статуса учебной партии
UPDATE shipment
   SET status = 'на проверке', updated_at = datetime('now')
 WHERE number = 'ПГ-2026-999';

-- Q12. Удаление учебной партии
DELETE FROM shipment WHERE number = 'ПГ-2026-999';
ROLLBACK;

-- Q13. Сводка из представления
SELECT number, accepted_at, shipper, status,
       total_places, total_weight_kg, item_count,
       violation_count, last_result
  FROM v_shipment_summary
 WHERE status IN ('на проверке', 'допущена')
 ORDER BY accepted_at DESC;

-- Q14. Рейтинг партий по весу внутри месяца
SELECT month, number, total_weight_kg,
       RANK() OVER (
           PARTITION BY month
           ORDER BY total_weight_kg DESC) AS place
  FROM (
      SELECT substr(accepted_at, 1, 7) AS month,
             number, total_weight_kg
        FROM shipment
       WHERE accepted_at >= '2026-01-01'
  )
 ORDER BY month, place;

-- Q15. План выполнения запроса
EXPLAIN QUERY PLAN
SELECT id, number, accepted_at
  FROM shipment
 WHERE status = 'на проверке'
   AND accepted_at BETWEEN '2026-01-01' AND '2026-12-31'
 ORDER BY accepted_at;
