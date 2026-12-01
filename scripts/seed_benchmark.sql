BEGIN;

INSERT INTO employees (name, email)
SELECT 'Сотрудник ' || n, 'benchmark-' || n || '@example.com'
FROM generate_series(1, 1000) AS series(n);

INSERT INTO equipment (name, inventory_number)
SELECT 'Предмет ' || n, 'BENCH-' || n
FROM generate_series(1, 10000) AS series(n);

WITH employee_ids AS (
    SELECT id, row_number() OVER (ORDER BY id) AS position
    FROM employees
),
equipment_ids AS (
    SELECT id, row_number() OVER (ORDER BY id) AS position
    FROM equipment
)
INSERT INTO loans (employee_id, equipment_id, issued_at, returned_at)
SELECT e.id,
       q.id,
       TIMESTAMPTZ '2025-01-01 00:00:00+00' + s.n * INTERVAL '1 minute',
       TIMESTAMPTZ '2025-01-01 01:00:00+00' + s.n * INTERVAL '1 minute'
FROM generate_series(0, 999999) AS s(n)
JOIN employee_ids AS e ON e.position = (s.n % 1000) + 1
JOIN equipment_ids AS q ON q.position = (s.n % 10000) + 1
ORDER BY s.n;

COMMIT;

ANALYZE loans;