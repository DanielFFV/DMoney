"""
Router de deudas (Task 2.3).

Endpoints montados bajo /api/v1/debts.
Router fino: solo validación, delega en DebtService.
"""

from datetime import date, datetime
from decimal import Decimal
from typing import Annotated, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, ConfigDict, Field

from app.api.dependencies import CurrentUser, DebtRepoDep
from app.services.debt_service import DebtService

router = APIRouter()


class DebtCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    institution: str = Field(min_length=1, max_length=200)
    debt_type: str = Field(min_length=1, max_length=50)
    original_amount: int = Field(gt=0, description="Monto original en COP")
    current_balance: int = Field(gt=0, description="Saldo actual en COP")
    ea_rate: Decimal = Field(ge=0, le=1, description="Tasa efectiva anual (0-1)")
    mv_rate: Decimal = Field(ge=0, le=1, description="Tasa mensual vigente (0-1)")
    daily_rate: Decimal = Field(ge=0, le=1, description="Tasa diaria (0-1)")
    start_date: date
    due_date: date
    next_payment_date: date
    monthly_fee: Optional[int] = Field(default=None, ge=0)
    insurance_fee: Optional[int] = Field(default=None, ge=0)
    end_date: Optional[date] = None
    total_installments: Optional[int] = Field(default=None, ge=1)
    installment_amount: Optional[int] = Field(default=None, ge=0)
    minimum_payment: Optional[int] = Field(default=None, ge=0)
    minimum_payment_pct: Optional[Decimal] = Field(default=None, ge=0, le=1)
    avalanche_priority: int = Field(default=0, ge=0)
    notes: Optional[str] = None


class DebtUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=200)
    institution: Optional[str] = Field(default=None, min_length=1, max_length=200)
    debt_type: Optional[str] = Field(default=None, min_length=1, max_length=50)
    original_amount: Optional[int] = Field(default=None, gt=0)
    current_balance: Optional[int] = Field(default=None, gt=0)
    ea_rate: Optional[Decimal] = Field(default=None, ge=0, le=1)
    mv_rate: Optional[Decimal] = Field(default=None, ge=0, le=1)
    daily_rate: Optional[Decimal] = Field(default=None, ge=0, le=1)
    start_date: Optional[date] = None
    due_date: Optional[date] = None
    next_payment_date: Optional[date] = None
    monthly_fee: Optional[int] = Field(default=None, ge=0)
    insurance_fee: Optional[int] = Field(default=None, ge=0)
    end_date: Optional[date] = None
    total_installments: Optional[int] = Field(default=None, ge=1)
    installment_amount: Optional[int] = Field(default=None, ge=0)
    minimum_payment: Optional[int] = Field(default=None, ge=0)
    minimum_payment_pct: Optional[Decimal] = Field(default=None, ge=0, le=1)
    avalanche_priority: Optional[int] = Field(default=None, ge=0)
    notes: Optional[str] = None


class DebtRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    name: str
    institution: str
    debt_type: str
    original_amount: int
    current_balance: int
    ea_rate: Decimal
    mv_rate: Decimal
    daily_rate: Decimal
    monthly_fee: Optional[int]
    insurance_fee: Optional[int]
    start_date: datetime
    due_date: date
    next_payment_date: date
    end_date: Optional[date]
    total_installments: Optional[int]
    paid_installments: int
    installment_amount: Optional[int]
    minimum_payment: Optional[int]
    minimum_payment_pct: Optional[Decimal]
    is_active: bool
    is_closed: bool
    closed_at: Optional[datetime]
    avalanche_priority: int
    notes: Optional[str]
    created_at: datetime
    updated_at: datetime


@router.post("", response_model=DebtRead, status_code=status.HTTP_201_CREATED)
async def create_debt(
    data: DebtCreate,
    current_user: CurrentUser,
    repo: DebtRepoDep,
) -> DebtRead:
    """Crea una nueva deuda."""
    service = DebtService(repo)
    try:
        domain = await service.add_debt(
            user_id=current_user.id,
            name=data.name,
            institution=data.institution,
            debt_type=data.debt_type,
            original_amount=data.original_amount,
            current_balance=data.current_balance,
            ea_rate=data.ea_rate,
            mv_rate=data.mv_rate,
            daily_rate=data.daily_rate,
            start_date=data.start_date,
            due_date=data.due_date,
            next_payment_date=data.next_payment_date,
            monthly_fee=data.monthly_fee,
            insurance_fee=data.insurance_fee,
            end_date=data.end_date,
            total_installments=data.total_installments,
            installment_amount=data.installment_amount,
            minimum_payment=data.minimum_payment,
            minimum_payment_pct=data.minimum_payment_pct,
            avalanche_priority=data.avalanche_priority,
            notes=data.notes,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)
        )
    return DebtRead.model_validate(domain)


@router.get("/monthly", response_model=list[DebtRead])
async def list_monthly_debts(
    current_user: CurrentUser,
    repo: DebtRepoDep,
    year: Annotated[int, Query(ge=1)],
    month: Annotated[int, Query(ge=1, le=12)],
) -> list[DebtRead]:
    """Lista las deudas activas de un mes."""
    service = DebtService(repo)
    domains = await service.get_monthly_debts(current_user.id, year, month)
    return [DebtRead.model_validate(d) for d in domains]


@router.get("/active", response_model=list[DebtRead])
async def list_active_debts(
    current_user: CurrentUser,
    repo: DebtRepoDep,
) -> list[DebtRead]:
    """Lista todas las deudas activas del usuario."""
    service = DebtService(repo)
    domains = await service.get_active_debts(current_user.id)
    return [DebtRead.model_validate(d) for d in domains]


@router.get("/total", response_model=int)
async def total_debt(
    current_user: CurrentUser,
    repo: DebtRepoDep,
) -> int:
    """Saldo total de todas las deudas del usuario."""
    service = DebtService(repo)
    return await service.get_total_debt(current_user.id)


@router.get("/{debt_id}", response_model=DebtRead)
async def get_debt(
    debt_id: int,
    current_user: CurrentUser,
    repo: DebtRepoDep,
) -> DebtRead:
    """Obtiene una deuda por su ID."""
    service = DebtService(repo)
    domain = await service.get_debt(debt_id)
    if domain is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Deuda no encontrada"
        )
    return DebtRead.model_validate(domain)


@router.patch("/{debt_id}", response_model=DebtRead)
async def update_debt(
    debt_id: int,
    data: DebtUpdate,
    current_user: CurrentUser,
    repo: DebtRepoDep,
) -> DebtRead:
    """Actualiza una deuda parcialmente."""
    service = DebtService(repo)
    existing = await service.get_debt(debt_id)
    if existing is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Deuda no encontrada"
        )
    try:
        domain = await service.update_debt(
            debt_id, **data.model_dump(exclude_unset=True)
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)
        )
    if domain is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Deuda no encontrada"
        )
    return DebtRead.model_validate(domain)


@router.delete("/{debt_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_debt(
    debt_id: int,
    current_user: CurrentUser,
    repo: DebtRepoDep,
) -> None:
    """Elimina una deuda."""
    service = DebtService(repo)
    deleted = await service.delete_debt(debt_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Deuda no encontrada"
        )
