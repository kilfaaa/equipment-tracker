from fastapi import APIRouter, status

from app.dependencies import AsyncLoanServiceDep
from app.repositories.loans import LoanRow
from app.schemas.loans import LoanCreate, LoanRead

router = APIRouter(prefix="/loans", tags=["loans"])


@router.post(
    "",
    response_model=LoanRead,
    status_code=status.HTTP_201_CREATED,
    responses={
        404: {"description": "Сотрудник или оборудование не найдены"},
        409: {"description": "Сотрудник неактивен, предмет выдан или лимит исчерпан"},
    },
)
async def issue_loan(
    data: LoanCreate,
    service: AsyncLoanServiceDep,
) -> LoanRow:
    return await service.issue_loan(data.employee_id, data.equipment_id)


@router.get("", response_model=list[LoanRead])
async def list_loans(
    service: AsyncLoanServiceDep,
    active: bool | None = None,
    employee_id: int | None = None,
) -> list[LoanRow]:
    return await service.list_loans(active=active, employee_id=employee_id)


@router.get(
    "/{loan_id}",
    response_model=LoanRead,
    responses={404: {"description": "Выдача не найдена"}},
)
async def get_loan(
    loan_id: int,
    service: AsyncLoanServiceDep,
) -> LoanRow:
    return await service.get_loan(loan_id)


@router.post(
    "/{loan_id}/return",
    response_model=LoanRead,
    responses={
        404: {"description": "Выдача не найдена"},
        409: {"description": "Выдача уже возвращена"},
    },
)
async def return_loan(
    loan_id: int,
    service: AsyncLoanServiceDep,
) -> LoanRow:
    return await service.return_loan(loan_id)