"""
Router de gastos (Task 2.3).

Endpoints montados bajo /api/v1/expenses.
Router fino: solo validación, delega en ExpenseService.
"""

from datetime import date as date_cls, datetime
from decimal import Decimal
from typing import Annotated, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, ConfigDict, Field

from app.api.dependencies import CurrentUser, ExpenseRepoDep
from app.services.expense_service import ExpenseService

router = APIRouter()


class ExpenseCreate(BaseModel):
    category: str = Field(min_length=1, max_length=50)
    amount: int = Field(gt=0, description="Monto en COP (entero)")
    description: str = Field(default="", max_length=200)
    date: date_cls = Field(description="Fecha del gasto (YYYY-MM-DD)")
    merchant: Optional[str] = Field(default=None, max_length=200)
    exchange_rate: Optional[Decimal] = None
    currency: str = Field(default="COP", max_length=3)
    subcategory: Optional[str] = Field(default=None, max_length=50)
    payment_method: Optional[str] = Field(default=None, max_length=50)
    installments: Optional[int] = Field(default=None, ge=1, le=60)
    current_installment: Optional[int] = Field(default=None, ge=1)
    is_recurring: bool = False
    frequency: Optional[str] = Field(default=None, max_length=20)
    gmail_message_id: Optional[str] = Field(default=None, max_length=255)
    content_hash: Optional[str] = Field(default=None, max_length=64)
    notes: Optional[str] = None


class ExpenseUpdate(BaseModel):
    category: Optional[str] = Field(default=None, min_length=1, max_length=50)
    amount: Optional[int] = Field(default=None, gt=0)
    description: Optional[str] = Field(default=None, max_length=200)
    date: Optional[date_cls] = None
    merchant: Optional[str] = Field(default=None, max_length=200)
    exchange_rate: Optional[Decimal] = None
    currency: Optional[str] = Field(default=None, max_length=3)
    subcategory: Optional[str] = Field(default=None, max_length=50)
    payment_method: Optional[str] = Field(default=None, max_length=50)
    installments: Optional[int] = Field(default=None, ge=1, le=60)
    current_installment: Optional[int] = Field(default=None, ge=1)
    is_recurring: Optional[bool] = None
    frequency: Optional[str] = Field(default=None, max_length=20)
    notes: Optional[str] = None


class ExpenseRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    amount: int
    exchange_rate: Optional[Decimal]
    currency: str
    description: str
    category: str
    subcategory: Optional[str]
    merchant: Optional[str]
    payment_method: Optional[str]
    installments: Optional[int]
    current_installment: Optional[int]
    is_recurring: bool
    frequency: Optional[str]
    spent_at: datetime
    gmail_message_id: Optional[str]
    content_hash: Optional[str]
    notes: Optional[str]
    created_at: datetime
    updated_at: datetime


@router.post("", response_model=ExpenseRead, status_code=status.HTTP_201_CREATED)
async def create_expense(
    data: ExpenseCreate,
    current_user: CurrentUser,
    repo: ExpenseRepoDep,
) -> ExpenseRead:
    """Crea un nuevo gasto."""
    service = ExpenseService(repo)
    try:
        domain = await service.add_expense(
            user_id=current_user.id,
            category=data.category,
            amount=data.amount,
            description=data.description,
            date=data.date,
            merchant=data.merchant,
            exchange_rate=data.exchange_rate,
            currency=data.currency,
            subcategory=data.subcategory,
            payment_method=data.payment_method,
            installments=data.installments,
            current_installment=data.current_installment,
            is_recurring=data.is_recurring,
            frequency=data.frequency,
            gmail_message_id=data.gmail_message_id,
            content_hash=data.content_hash,
            notes=data.notes,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)
        )
    return ExpenseRead.model_validate(domain)


@router.get("/monthly", response_model=list[ExpenseRead])
async def list_monthly_expenses(
    current_user: CurrentUser,
    repo: ExpenseRepoDep,
    year: Annotated[int, Query(ge=1)],
    month: Annotated[int, Query(ge=1, le=12)],
) -> list[ExpenseRead]:
    """Lista los gastos de un mes (year y month requeridos)."""
    service = ExpenseService(repo)
    domains = await service.get_monthly_expenses(current_user.id, year, month)
    return [ExpenseRead.model_validate(d) for d in domains]


@router.get("/total", response_model=int)
async def total_expense(
    current_user: CurrentUser,
    repo: ExpenseRepoDep,
    start_date: date_cls = Query(...),
    end_date: date_cls = Query(...),
) -> int:
    """Suma de gastos en un rango de fechas."""
    service = ExpenseService(repo)
    return await service.get_total_expense(current_user.id, start_date, end_date)


@router.get("/{expense_id}", response_model=ExpenseRead)
async def get_expense(
    expense_id: int,
    current_user: CurrentUser,
    repo: ExpenseRepoDep,
) -> ExpenseRead:
    """Obtiene un gasto por su ID."""
    service = ExpenseService(repo)
    domain = await service.get_expense(expense_id, current_user.id)
    if domain is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Gasto no encontrado"
        )
    return ExpenseRead.model_validate(domain)


@router.patch("/{expense_id}", response_model=ExpenseRead)
async def update_expense(
    expense_id: int,
    data: ExpenseUpdate,
    current_user: CurrentUser,
    repo: ExpenseRepoDep,
) -> ExpenseRead:
    """Actualiza un gasto parcialmente."""
    service = ExpenseService(repo)
    existing = await service.get_expense(expense_id, current_user.id)
    if existing is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Gasto no encontrado"
        )
    try:
        domain = await service.update_expense(
            expense_id, current_user.id, **data.model_dump(exclude_unset=True)
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)
        )
    if domain is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Gasto no encontrado"
        )
    return ExpenseRead.model_validate(domain)


@router.delete("/{expense_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_expense(
    expense_id: int,
    current_user: CurrentUser,
    repo: ExpenseRepoDep,
) -> None:
    """Elimina un gasto."""
    service = ExpenseService(repo)
    deleted = await service.delete_expense(expense_id, current_user.id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Gasto no encontrado"
        )
