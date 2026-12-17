# Equipment Tracker

Equipment Tracker — API для учёта выдачи рабочего оборудования сотрудникам. Приложение хранит сотрудников, оборудование и историю выдач в PostgreSQL. HTTP API написан на FastAPI, запросы к базе выполняются через SQLAlchemy, а изменения схемы управляются через Alembic.

Правила выдачи:

- У предмета может быть только одна активная выдача.
- У сотрудника может быть не больше трёх активных выдач.
- Неактивному сотруднику нельзя выдать оборудование.
- Сотрудника с активными выдачами нельзя деактивировать.
- После возврата предмет можно выдать снова.

## Установка и запуск

Проект использует Python 3.14, PostgreSQL 18.6, FastAPI, Pydantic, Uvicorn, SQLAlchemy 2.1.9 и Alembic 1.20.1. Для асинхронных запросов используется asyncpg 0.32.0, для Alembic и синхронного доступа к базе — psycopg 3.3.6. Версии Python-библиотек зафиксированы в `requirements.txt`.

Из корня проекта создайте виртуальное окружение и установите зависимости:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Для локального запуска создайте пустую базу `equipment_tracker`. В примерах `equipment_tracker_lab` — локальная учебная роль с доступом к базам проекта. Её можно создать через pgAdmin или командой `createuser --pwprompt equipment_tracker_lab`.

```bash
createdb --owner=equipment_tracker_lab equipment_tracker
```

Задайте `DATABASE_URL`, подставив свои учётные данные, и примените миграции:

```bash
export DATABASE_URL="postgresql+psycopg://equipment_tracker_lab:PASSWORD@localhost:5432/equipment_tracker"
alembic upgrade head
python -m uvicorn app.main:app --reload
```

Название базы берётся из `DATABASE_URL`. Асинхронный движок использует те же параметры подключения с диалектом `postgresql+asyncpg`. При запуске через PyCharm укажите переменную в конфигурации запуска. Учётные данные хранятся в окружении. Для новой базы достаточно `alembic upgrade head`. Файл `schema.sql` сохраняет исходную схему для сравнения с первой ревизией.

Интерактивная документация доступна в [Swagger UI](http://127.0.0.1:8000/docs). `/health` проверяет, что API запущен. Для проверки подключения к базе подойдёт `GET /employees`.

## Миграции Alembic

`alembic/env.py` получает адрес базы из `DATABASE_URL` и передаёт `Base.metadata` в Alembic. История хранится в файлах `alembic/versions/`, а применённая ревизия каждой базы — в её таблице `alembic_version`.

| Ревизия | Изменение | Откат |
|---|---|---|
| `22d34492cd17` | Создаёт таблицы `employees`, `equipment`, `loans`, ограничения и частичный уникальный индекс активной выдачи | Удаляет индекс и таблицы с учётом внешних ключей |
| `d93c64bc9761` | Добавляет `equipment.serial_number` типа `VARCHAR(64)` с возможностью хранить `NULL` | Удаляет столбец вместе с записанными серийными номерами |
| `39e1d526caa8` | Добавляет B-tree индекс `ix_loans_employee_id_id` на `loans(employee_id, id)` | Удаляет индекс |

```bash
alembic history
alembic current
```

`history` показывает цепочку ревизий из файлов, `current` — состояние подключённой базы. Миграция `serial_number` создана через `--autogenerate` и сверена перед применением. На учебной базе проверено, что после добавления столбца существующие записи сохраняются. После удаления и повторного добавления столбца серийный номер снова равен `NULL`.

## Маршруты

| Метод | Путь | Действие | Успех | Ошибки |
|---|---|---|---|---|
| GET | `/health` | Проверить запуск API | 200 | — |
| POST | `/employees` | Создать сотрудника | 201 | 409, 422 |
| GET | `/employees` | Получить список сотрудников | 200 | — |
| GET | `/employees/{id}` | Найти сотрудника | 200 | 404, 422 |
| PATCH | `/employees/{id}/deactivate` | Деактивировать сотрудника | 200 | 404, 409, 422 |
| POST | `/equipment` | Добавить предмет | 201 | 409, 422 |
| GET | `/equipment` | Получить список оборудования | 200 | — |
| GET | `/equipment/{id}` | Найти предмет | 200 | 404, 422 |
| POST | `/loans` | Выдать предмет сотруднику | 201 | 404, 409, 422 |
| GET | `/loans?active=true&employee_id=1` | Получить выдачи с необязательными фильтрами | 200 | 422 |
| GET | `/loans/{id}` | Найти выдачу | 200 | 404, 422 |
| POST | `/loans/{id}/return` | Вернуть предмет | 200 | 404, 409, 422 |

Ошибки `404` и `409` возвращаются в формате `{"detail": "текст"}`. Ошибки валидации (`422`) формирует FastAPI.

### Сценарий выдачи и возврата

1. Через `POST /employees` создайте сотрудника, например `{"name": "Иван", "email": "ivan@example.com"}`.
2. Через `POST /equipment` добавьте предмет, например `{"name": "Ноутбук", "inventory_number": "INV-001"}`.
3. Передайте полученные ID в `POST /loans`, например `{"employee_id": 1, "equipment_id": 1}`. Ожидается `201 Created` и `returned_at: null`. Выдача появляется в `GET /loans?active=true`.
4. Вызовите `POST /loans/{id}/return` с ID выдачи. Ожидается `200 OK` и заполненное поле `returned_at`. Выдача появляется в `GET /loans?active=false`.
5. Повторите `POST /loans` для того же сотрудника и предмета. Новая выдача получит отдельный ID.

## Устройство проекта

```text
app/
  main.py            FastAPI, роутеры и обработчики ошибок
  database.py        Engine и фабрика сессий SQLAlchemy
  dependencies.py    создание сервисов и граница транзакции
  exceptions.py      NotFoundError и ConflictError
  routers/           HTTP-маршруты
  schemas/           Pydantic-схемы
  services/          бизнес-правила
  repositories/      протоколы и реализации доступа к данным
    models.py        ORM-модели Employee, Equipment и Loan
alembic/
  env.py             подключение Alembic к PostgreSQL и Base.metadata
  versions/          три ревизии схемы
tests/
  fakes.py           репозитории в памяти
  conftest.py        общие фикстуры
  test_services/     тесты бизнес-правил
  test_api/          тесты HTTP-слоя
  integration/       интеграционные тесты на PostgreSQL
scripts/
  seed_benchmark.sql генератор данных для замеров
docs/
  index-benchmark.md отчёт с полными планами запросов
schema.sql           исходная схема PostgreSQL
```

Роутеры передают проверенные данные сервисам. Сервисы применяют бизнес-правила и вызывают методы репозиториев через `Protocol`. В `dependencies.py` FastAPI подключает реализации на SQLAlchemy. Каждый ORM-репозиторий преобразует полученные объекты в типизированные словари `EmployeeRow`, `EquipmentRow` или `LoanRow`. Pydantic-схемы описывают входные и выходные данные HTTP API.

### Транзакции и ограничения

`get_session()` создаёт одну `Session` для запроса, которому требуется база. Все репозитории внутри операции получают эту сессию. При успешном выходе из `session_factory.begin()` SQLAlchemy выполняет `commit()`, при исключении — `rollback()`. Благодаря `scope="function"` транзакция завершается до отправки HTTP-ответа.

При создании сотрудника и оборудования `flush()` отправляет `INSERT` и позволяет получить ID внутри открытой транзакции. При создании выдачи `session.scalars(stmt)` выполняет `INSERT ... RETURNING`. В обоих случаях окончательная фиксация выполняется в общей зависимости.

- `SELECT ... FOR UPDATE` блокирует строку сотрудника при выдаче и деактивации и строку выдачи при возврате. Блокировки держатся до завершения транзакции.
- Индекс `uq_loans_active_equipment` действует для строк с `returned_at IS NULL` и обеспечивает максимум одну активную выдачу предмета.
- PostgreSQL также проверяет уникальность email и инвентарного номера, непустые обязательные поля, допустимое время возврата и внешние ключи с `ON DELETE RESTRICT`.

## Тесты

Обычные тесты работают с репозиториями в памяти и проверяют бизнес-правила, валидацию и HTTP-ответы. Их можно запустить без PostgreSQL:

```bash
python -m pytest -q tests/test_services tests/test_api
python -m mypy app tests --disallow-untyped-defs
```

После перехода на ORM в обычном наборе прошло **82 теста**. GitHub Actions запускает mypy и pytest при `push` и `pull request`.

### Интеграционные тесты

Создайте отдельную базу для интеграционных тестов:

```bash
createdb --owner=equipment_tracker_lab equipment_tracker_test
export TEST_DATABASE_URL="postgresql+psycopg://equipment_tracker_lab:PASSWORD@localhost:5432/equipment_tracker_test"

python -m pytest -q tests/integration
python -m pytest -q tests/integration
```

При отсутствии `TEST_DATABASE_URL` интеграционные тесты пропускаются. Фикстура создаёт отдельную схему для каждого теста, направляет туда Alembic и SQLAlchemy через `search_path`, а после проверки удаляет созданную схему с её содержимым.

- **Миграция сохраняет данные.** Тест поднимает первую ревизию, фиксирует сотрудника, предмет и выдачу, затем применяет вторую ревизию. Новое подключение проверяет ID, связи и поля всех трёх записей. У существующего предмета `serial_number` сначала равен `NULL`, затем тест записывает и считывает серийный номер.
- **HTTP-выдача фиксируется.** Тест поднимает схему до `head`, создаёт сотрудника и предмет, вызывает `POST /loans` через `TestClient` и проверяет `201`. Независимая SQLAlchemy-сессия находит выдачу по ID из ответа и проверяет связи и `returned_at`.

### Ручные проверки на PostgreSQL

Через Swagger проверены выдача, возврат, повторная выдача и ответы `409` для занятого предмета, повторного возврата, превышения лимита и деактивации сотрудника с активной выдачей. В двух подключениях проверена блокировка `FOR UPDATE NOWAIT` с ошибкой `55P03`. Прямая вставка второй активной выдачи вернула `23505` с именем `uq_loans_active_equipment`.

Для проверки отката создал сотрудника через `SqlAlchemyEmployeeRepository.create()` внутри `session_factory.begin()`. После успешного `flush()` получил ID и намеренно выбросил исключение внутри `with`. После выхода из блока поиск по тому же email в новой сессии вернул `None`.

## Эксперимент с индексом

Создайте отдельную пустую базу для замеров и примените миграции до второй ревизии:

```bash
createdb --owner=equipment_tracker_lab equipment_tracker_benchmark
export BENCHMARK_DATABASE_URL="postgresql+psycopg://equipment_tracker_lab:PASSWORD@localhost:5432/equipment_tracker_benchmark"

DATABASE_URL="$BENCHMARK_DATABASE_URL" alembic upgrade d93c64bc9761

psql -h localhost -U equipment_tracker_lab -d equipment_tracker_benchmark \
  -v ON_ERROR_STOP=1 -f scripts/seed_benchmark.sql
```

Скрипт загружает **1 000 сотрудников, 10 000 предметов и 1 000 000 закрытых выдач**, затем выполняет `ANALYZE loans`. Запускайте его один раз на пустой схеме.

На второй ревизии выполните один прогревочный запуск и пять измерений:

```sql
EXPLAIN (ANALYZE, BUFFERS)
SELECT id, employee_id, equipment_id, issued_at, returned_at
FROM loans
WHERE employee_id = 1
ORDER BY id;
```

Затем добавьте индекс третьей ревизией:

```bash
DATABASE_URL="$BENCHMARK_DATABASE_URL" alembic upgrade 39e1d526caa8
```

Выполните `ANALYZE loans;` в экспериментальной базе и повторите прогрев и пять измерений с тем же SQL и тем же сотрудником.

В эксперименте запрос выбирал 1 000 выдач, то есть 0,1% таблицы. Медиана снизилась с **30.593 мс до 2.049 мс**, примерно в **15 раз**. PostgreSQL перешёл с `Parallel Seq Scan` на `Bitmap Index Scan` и `Bitmap Heap Scan`. Сортировка по `id` сохранилась. Индекс занимал **22 487 040 байт**. После отката третьей ревизии индекс исчез, а в таблице осталось 1 000 000 выдач.

Полные планы, пять замеров для каждого варианта и результат отката приведены в [отчёте об эксперименте](docs/index-benchmark.md).

## Прямой SQL и ORM

В старом `get_by_email()` репозиторий выполнял `SELECT ... FROM employees WHERE email = %s` через `cursor.execute()`. ORM-реализация строит запрос через `select(Employee).where(Employee.email == email)`. `session.scalars(stmt).one_or_none()` возвращает объект `Employee` или `None`, а `_to_row()` преобразует объект в `EmployeeRow`.

ORM позволяет собирать запросы из атрибутов модели и добавлять условия по мере необходимости. При работе с ORM важно понимать, когда выполняется SQL, какие объекты отслеживает `Session` и где заканчивается транзакция.

## Использование AI

В предыдущей версии проекта использовал Claude, а при переходе на SQLAlchemy и работе с Alembic — ChatGPT. Использовал помощников для объяснения тем, разбора ошибок и примеров кода. Результаты проверял через pytest, Swagger и отдельные сценарии в PostgreSQL.
