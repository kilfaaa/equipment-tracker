import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy.engine import URL

from sqlalchemy import create_engine, text
from sqlalchemy.pool import NullPool


def test_serial_number_migration_preserves_data(
    postgres_schema_url: URL,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv(
        "DATABASE_URL",
        postgres_schema_url.render_as_string(hide_password=False),
    )
    config = Config("alembic.ini")
    command.upgrade(config, "22d34492cd17")

    seed = text("""
        WITH employee AS (
            INSERT INTO employees (name, email)
            VALUES ('Иван', 'migration-test@example.com')
            RETURNING id
        ),
        item AS (
            INSERT INTO equipment (name, inventory_number)
            VALUES ('Ноутбук', 'MIGRATION-TEST-001')
            RETURNING id
        )
        INSERT INTO loans (employee_id, equipment_id, issued_at)
        SELECT employee.id, item.id, now()
        FROM employee CROSS JOIN item
    """)

    snapshot = text("""
        SELECT l.id AS loan_id, l.employee_id, l.equipment_id,
               l.issued_at, l.returned_at,
               e.name AS employee_name, e.email, e.is_active,
               q.name AS equipment_name, q.inventory_number
        FROM loans AS l
        JOIN employees AS e ON e.id = l.employee_id
        JOIN equipment AS q ON q.id = l.equipment_id
    """)

    serial_number_query = text("""
        SELECT serial_number
        FROM equipment
        WHERE id = :equipment_id
    """)

    engine = create_engine(postgres_schema_url, poolclass=NullPool)

    try:
        with engine.begin() as connection:
            connection.execute(seed)
            before = dict(connection.execute(snapshot).mappings().one())

        command.upgrade(config, "d93c64bc9761")

        params = {"equipment_id": before["equipment_id"]}
        with engine.connect() as connection:
            after = dict(connection.execute(snapshot).mappings().one())
            assert after == before
            assert connection.execute(serial_number_query, params).scalar_one() is None

        with engine.begin() as connection:
            connection.execute(
                text("""
                    UPDATE equipment
                    SET serial_number = :serial_number
                    WHERE id = :equipment_id
                """),
                {**params, "serial_number": "SN-007"},
            )

        with engine.connect() as connection:
            assert connection.execute(
                serial_number_query, params
            ).scalar_one() == "SN-007"
    finally:
        engine.dispose()