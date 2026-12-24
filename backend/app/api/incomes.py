"""
Router de ingresos (Task 2.3).

Endpoints montados bajo /api/v1/incomes.
Router fino: solo validación, delega en IncomeService.
"""

from datetime import date as date_cls, datetime
from decimal import Decimal
from typing import Annotated, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, ConfigDict, Field

from app.api.dependencies import CurrentUser, IncomeRepoDep
from app.services.income_service import IncomeService

router = APIRouter()


class IncomeCreate(BaseModel):
    category: str = Field(min_length=1, max_length=50)
    amount: int = Field(gt=0, description="Monto en COP (entero)")
    description: str = Field(default="", max_length=200)
    date: date_cls = Field(description="Fecha de recepción (YYYY-MM-DD)")
    source: str = Field(min_length=1, max_length=100)
    exchange_rate: Optional[Decimal] = None
    currency: str = Field(default="COP", max_length=3)
    is_recurring: bool = False
    frequency: Optional[str] = Field(default=None, max_length=20)
    expected_at: Optional[datetime] = None
    gmail_message_id: Optional[str] = Field(default=None, max_length=255)
    content_hash: Optional[str] = Field(default=None, max_length=64)
    notes: Optional[str] = None


class IncomeUpdate(BaseModel):
    category: Optional[str] = Field(default=None, min_length=1, max_length=50)
    amount: Optional[int] = Field(default=None, gt=0)
    description: Optional[str] = Field(default=None, max_length=200)
    date: Optional[date_cls] = None
    source: Optional[str] = Field(default=None, min_length=1, max_length=100)
    exchange_rate: Optional[Decimal] = None
    currency: Optional[str] = Field(default=None, max_length=3)
    is_recurring: Optional[bool] = None
    frequency: Optional[str] = Field(default=None, max_length=20)
    expected_at: Optional[datetime] = None
    notes: Optional[str] = None


class IncomeRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    amount: int
    exchange_rate: Optional[Decimal]
    currency: str
    description: str
    category: str
    source: str
    is_recurring: bool
    frequency: Optional[str]
    received_at: datetime
    expected_at: Optional[datetime]
    gmail_message_id: Optional[str]
    content_hash: Optional[str]
    notes: Optional[str]
    created_at: datetime
    updated_at: datetime


@router.post("", response_model=IncomeRead, status_code=status.HTTP_201_CREATED)
async def create_income(
    data: IncomeCreate,
    current_user: CurrentUser,
    repo: IncomeRepoDep,
) -> IncomeRead:
    """Crea un nuevo ingreso."""
    service = IncomeService(repo)
    try:
        domain = await service.add_income(
            user_id=current_user.id,
            category=data.category,
            amount=data.amount,
            description=data.description,
            date=data.date,
            source=data.source,
            exchange_rate=data.exchange_rate,
            currency=data.currency,
            is_recurring=data.is_recurring,
            frequency=data.frequency,
            expected_at=data.expected_at,
            gmail_message_id=data.gmail_message_id,
            content_hash=data.content_hash,
            notes=data.notes,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)
        )
    return IncomeRead.model_validate(domain)


@router.get("/monthly", response_model=list[IncomeRead])
async def list_monthly_incomes(
    current_user: CurrentUser,
    repo: IncomeRepoDep,
    year: Annotated[int, Query(ge=1)],
    month: Annotated[int, Query(ge=1, le=12)],
) -> list[IncomeRead]:
    """Lista los ingresos de un mes (year y month requeridos)."""
    service = IncomeService(repo)
    domains = await service.get_monthly_incomes(current_user.id, year, month)
    return [IncomeRead.model_validate(d) for d in domains]


@router.get("/total", response_model=int)
async def total_income(
    current_user: CurrentUser,
    repo: IncomeRepoDep,
    start_date: date_cls = Query(...),
    end_date: date_cls = Query(...),
) -> int:
    """Suma de ingresos en un rango de fechas."""
    service = IncomeService(repo)
    return await service.get_total_income(current_user.id, start_date, end_date)


@router.get("/{income_id}", response_model=IncomeRead)
async def get_income(
    income_id: int,
    current_user: CurrentUser,
    repo: IncomeRepoDep,
) -> IncomeRead:
    """Obtiene un ingreso por su ID."""
    service = IncomeService(repo)
    domain = await service.get_income(income_id, current_user.id)
    if domain is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Ingreso no encontrado"
        )
    return IncomeRead.model_validate(domain)


@router.patch("/{income_id}", response_model=IncomeRead)
async def update_income(
    income_id: int,
    data: IncomeUpdate,
    current_user: CurrentUser,
    repo: IncomeRepoDep,
) -> IncomeRead:
    """Actualiza un ingreso parcialmente."""
    service = IncomeService(repo)
    existing = await service.get_income(income_id, current_user.id)
    if existing is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Ingreso no encontrado"
        )
    try:
        domain = await service.update_income(
            income_id, current_user.id, **data.model_dump(exclude_unset=True)
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)
        )
    if domain is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Ingreso no encontrado"
        )
    return IncomeRead.model_validate(domain)


@router.delete("/{income_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_income(
    income_id: int,
    current_user: CurrentUser,
    repo: IncomeRepoDep,
) -> None:
    """Elimina un ingreso."""
    service = IncomeService(repo)
    deleted = await service.delete_income(income_id, current_user.id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Ingreso no encontrado"
        )
