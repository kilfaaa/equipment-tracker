from collections.abc import Iterator
from dataclasses import dataclass

import pytest
from fastapi.testclient import TestClient

from app.dependencies import (
    get_employee_service,
    get_equipment_service,
    get_loan_service,
)
from app.main import app
from app.services.employees import EmployeeService
from app.services.equipment import EquipmentService
from app.services.loans import LoanService
from tests.fakes import (
    FakeEmployeeRepository,
    FakeEquipmentRepository,
    FakeLoanRepository,
)

from app.dependencies import get_async_employee_read_service
from app.services.employees import AsyncEmployeeReadService
from tests.fakes import FakeAsyncEmployeeReader


@pytest.fixture
def api_client() -> Iterator[tuple[TestClient, FakeEmployeeRepository]]:
    repo = FakeEmployeeRepository()
    app.dependency_overrides[get_employee_service] = lambda: EmployeeService(
        repo, FakeLoanRepository()
    )
    app.dependency_overrides[get_async_employee_read_service] = (
        lambda: AsyncEmployeeReadService(FakeAsyncEmployeeReader(repo))
    )
    client = TestClient(app)
    yield client, repo
    app.dependency_overrides.clear()


@pytest.fixture
def equipment_api_client() -> Iterator[tuple[TestClient, FakeEquipmentRepository]]:
    repo = FakeEquipmentRepository()
    app.dependency_overrides[get_equipment_service] = lambda: EquipmentService(repo)
    client = TestClient(app)
    yield client, repo
    app.dependency_overrides.clear()


@dataclass
class ApiWorld:
    client: TestClient
    employees: FakeEmployeeRepository
    equipment: FakeEquipmentRepository
    loans: FakeLoanRepository


@pytest.fixture
def world() -> Iterator[ApiWorld]:
    employees = FakeEmployeeRepository()
    equipment = FakeEquipmentRepository()
    loans = FakeLoanRepository()

    app.dependency_overrides[get_employee_service] = lambda: EmployeeService(
        employees, loans
    )
    app.dependency_overrides[get_equipment_service] = lambda: EquipmentService(
        equipment
    )
    app.dependency_overrides[get_loan_service] = lambda: LoanService(
        loans, employees, equipment
    )

    yield ApiWorld(TestClient(app), employees, equipment, loans)
    app.dependency_overrides.clear()