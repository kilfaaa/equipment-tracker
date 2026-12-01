import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.engine import URL
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import NullPool

from app.database import get_engine, get_session_factory
from app.main import app
from app.repositories.models import Employee, Equipment, Loan


def test_issue_loan_is_committed(
    postgres_schema_url: URL,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv(
        "DATABASE_URL",
        postgres_schema_url.render_as_string(hide_password=False),
    )
    command.upgrade(Config("alembic.ini"), "head")

    get_session_factory.cache_clear()
    get_engine.cache_clear()
    app_engine = get_engine()
    test_engine = create_engine(postgres_schema_url, poolclass=NullPool)
    test_sessions = sessionmaker(test_engine)

    try:
        with test_sessions.begin() as session:
            employee = Employee(name="Иван", email="loan-api@example.com")
            equipment = Equipment(name="Ноутбук", inventory_number="LOAN-API-001")
            session.add_all([employee, equipment])
            session.flush()
            employee_id = employee.id
            equipment_id = equipment.id

        with TestClient(app) as client:
            response = client.post(
                "/loans",
                json={"employee_id": employee_id, "equipment_id": equipment_id},
            )

        assert response.status_code == 201, response.text
        loan_id = response.json()["id"]

        with test_sessions() as session:
            loan = session.get(Loan, loan_id)
            assert loan is not None
            assert loan.employee_id == employee_id
            assert loan.equipment_id == equipment_id
            assert loan.returned_at is None
    finally:
        test_engine.dispose()
        app_engine.dispose()
        get_session_factory.cache_clear()
        get_engine.cache_clear()