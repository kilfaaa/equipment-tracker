from collections.abc import Iterator
from dataclasses import dataclass

import pytest
from fastapi.testclient import TestClient

from app.dependencies import (
    get_async_employee_read_service,
    get_async_equipment_service,
    get_async_loan_service,
    get_employee_service,
    get_equipment_service,
)
from app.main import app
from app.services.employees import AsyncEmployeeReadService, EmployeeService
from app.services.equipment import AsyncEquipmentService, EquipmentService
from app.services.loans import AsyncLoanService
from tests.fakes import (
    FakeAsyncEmployeeReader,
    FakeAsyncEquipmentRepository,
    FakeAsyncLoanRepository,
    FakeEmployeeRepository,
    FakeEquipmentRepository,
    FakeLoanRepository,
)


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

    app.dependency_overrides[get_async_equipment_service] = (
        lambda: AsyncEquipmentService(FakeAsyncEquipmentRepository(repo))
    )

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
    app.dependency_overrides[get_async_loan_service] = lambda: AsyncLoanService(
        FakeAsyncLoanRepository(loans),
        FakeAsyncEmployeeReader(employees),
        FakeAsyncEquipmentRepository(equipment),
    )

    yield ApiWorld(TestClient(app), employees, equipment, loans)
    app.dependency_overrides.clear()