from collections.abc import AsyncIterator, Iterator
from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Session

from app.database import get_async_session_factory, get_session_factory
from app.repositories.employees import (
    AsyncSqlAlchemyEmployeeRepository,
    SqlAlchemyEmployeeRepository,
)
from app.repositories.equipment import (
    AsyncSqlAlchemyEquipmentRepository,
    SqlAlchemyEquipmentRepository,
)
from app.repositories.loans import (
    AsyncSqlAlchemyLoanRepository,
    SqlAlchemyLoanRepository,
)
from app.services.employees import AsyncEmployeeReadService, EmployeeService
from app.services.equipment import AsyncEquipmentService, EquipmentService
from app.services.loans import AsyncLoanService, LoanService


def get_session() -> Iterator[Session]:
    session_factory = get_session_factory()
    with session_factory.begin() as session:
        yield session


SessionDep = Annotated[Session, Depends(get_session, scope="function")]


async def get_async_session() -> AsyncIterator[AsyncSession]:
    session_factory = get_async_session_factory()
    async with session_factory.begin() as session:
        yield session


AsyncSessionDep = Annotated[
    AsyncSession, Depends(get_async_session, scope="function")
]


def get_async_loan_service(session: AsyncSessionDep) -> AsyncLoanService:
    return AsyncLoanService(
        AsyncSqlAlchemyLoanRepository(session),
        AsyncSqlAlchemyEmployeeRepository(session),
        AsyncSqlAlchemyEquipmentRepository(session),
    )


AsyncLoanServiceDep = Annotated[AsyncLoanService, Depends(get_async_loan_service)]


def get_async_equipment_service(session: AsyncSessionDep) -> AsyncEquipmentService:
    return AsyncEquipmentService(AsyncSqlAlchemyEquipmentRepository(session))


AsyncEquipmentServiceDep = Annotated[
    AsyncEquipmentService, Depends(get_async_equipment_service)
]


def get_async_employee_read_service(
    session: AsyncSessionDep,
) -> AsyncEmployeeReadService:
    return AsyncEmployeeReadService(AsyncSqlAlchemyEmployeeRepository(session))


AsyncEmployeeReadServiceDep = Annotated[
    AsyncEmployeeReadService, Depends(get_async_employee_read_service)
]


def get_employee_service(session: SessionDep) -> EmployeeService:
    return EmployeeService(
        SqlAlchemyEmployeeRepository(session),
        SqlAlchemyLoanRepository(session),
    )


def get_equipment_service(session: SessionDep) -> EquipmentService:
    return EquipmentService(SqlAlchemyEquipmentRepository(session))


def get_loan_service(session: SessionDep) -> LoanService:
    return LoanService(
        SqlAlchemyLoanRepository(session),
        SqlAlchemyEmployeeRepository(session),
        SqlAlchemyEquipmentRepository(session),
    )


EmployeeServiceDep = Annotated[EmployeeService, Depends(get_employee_service)]
EquipmentServiceDep = Annotated[EquipmentService, Depends(get_equipment_service)]
LoanServiceDep = Annotated[LoanService, Depends(get_loan_service)]