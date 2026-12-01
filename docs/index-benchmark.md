## Замер индекса `ix_loans_employee_id_id`

Эксперимент проведён в отдельной базе `equipment_tracker_benchmark`. Скрипт `scripts/seed_benchmark.sql` загружает в пустую базу **1 000 сотрудников, 10 000 предметов и 1 000 000 выдач**. В замерах использован сотрудник с `employee_id = 1`. Запрос вернул **1 000 выдач**, то есть **0,1% таблицы `loans`**. После отката индекса подсчёт подтвердил 1 000 000 выдач в таблице и 1 000 выдач сотрудника № 1.

На второй ревизии `d93c64bc9761` измерил запрос без составного индекса. Затем применил ревизию `39e1d526caa8` и повторил измерение с индексом `(employee_id, id)` на тех же данных. После загрузки данных и после создания индекса выполнил `ANALYZE loans`. В каждой серии сделал один прогревочный запуск и пять измерений.

```sql
EXPLAIN (ANALYZE, BUFFERS)
SELECT id, employee_id, equipment_id, issued_at, returned_at
FROM loans
WHERE employee_id = 1
ORDER BY id;
```

| Метрика | Без индекса | С индексом |
|---|---|---|
| Пять значений `Execution Time`, мс | 33.685, 31.816, 29.886, 29.416, 30.593 | 2.348, 2.860, 2.049, 1.958, 1.987 |
| Медиана, мс | **30.593** | **2.049** |
| Поиск строк | `Parallel Seq Scan` с `Filter` | `Bitmap Index Scan` с `Index Cond`, затем `Bitmap Heap Scan` |
| Сортировка | `Sort` по `id` и `Gather Merge` | `Sort` по `id` |
| Фактическое число строк | 1 000 | 1 000 |
| `shared hit` на верхнем узле сохранённого плана | 7 427 | 1 005 |

Без индекса PostgreSQL параллельно просканировал таблицу и отсеял около 999 000 строк. С индексом PostgreSQL нашёл нужные записи по `employee_id` и обратился к 1 000 страницам таблицы. `Bitmap Heap Scan` читает страницы в физическом порядке, поэтому PostgreSQL сохранил отдельную сортировку по `id`. На этом наборе данных индекс ускорил запрос примерно в **15 раз по медиане**.

Индекс занимал **22 487 040 байт** (`21 MB` по выводу PostgreSQL). Он требует места и дополнительной работы при вставках, удалениях и изменениях индексируемых полей. После `alembic downgrade d93c64bc9761` проверка через `to_regclass()` вернула `NULL`. Подсчёт подтвердил сохранность количества выдач.

### Полный план без индекса

```text
Gather Merge  (cost=13579.40..13695.40 rows=996 width=28) (actual time=29.285..30.517 rows=1000.00 loops=1)
  Workers Planned: 2
  Workers Launched: 2
  Buffers: shared hit=7427
  ->  Sort  (cost=12579.38..12580.42 rows=415 width=28) (actual time=23.919..23.928 rows=333.33 loops=3)
        Sort Key: id
        Sort Method: quicksort  Memory: 45kB
        Buffers: shared hit=7427
        Worker 0:  Sort Method: quicksort  Memory: 38kB
        Worker 1:  Sort Method: quicksort  Memory: 38kB
        ->  Parallel Seq Scan on loans  (cost=0.00..12561.33 rows=415 width=28) (actual time=0.061..23.815 rows=333.33 loops=3)
              Filter: (employee_id = 1)
              Rows Removed by Filter: 333000
              Buffers: shared hit=7353
Planning:
  Buffers: shared hit=1
Planning Time: 0.140 ms
Execution Time: 30.593 ms
```

### Полный план с индексом

В этом запуске `Execution Time` составил 1.987 мс. Медиана пяти запусков составила 2.049 мс.

```text
Sort  (cost=2819.63..2822.12 rows=997 width=28) (actual time=1.901..1.932 rows=1000.00 loops=1)
  Sort Key: id
  Sort Method: quicksort  Memory: 71kB
  Buffers: shared hit=1005
  ->  Bitmap Heap Scan on loans  (cost=20.15..2769.97 rows=997 width=28) (actual time=0.390..1.836 rows=1000.00 loops=1)
        Recheck Cond: (employee_id = 1)
        Heap Blocks: exact=1000
        Buffers: shared hit=1005
        ->  Bitmap Index Scan on ix_loans_employee_id_id  (cost=0.00..19.90 rows=997 width=0) (actual time=0.262..0.262 rows=1000.00 loops=1)
              Index Cond: (employee_id = 1)
              Index Searches: 1
              Buffers: shared hit=5
Planning:
  Buffers: shared hit=1
Planning Time: 0.180 ms
Execution Time: 1.987 ms
```