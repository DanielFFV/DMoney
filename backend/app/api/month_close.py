"""
Router de cierre mensual (Task 2.3).

Endpoints montados bajo /api/v1/month_close.
Router fino: solo validación, delega en MonthCloseService.
"""

from datetime import date, datetime
from decimal import Decimal
from typing import Annotated, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, ConfigDict, Field

from app.api.dependencies import CurrentUser, MonthCloseRepoDep
from app.services.month_close_service import MonthCloseService

router = APIRouter()


class MonthCloseCreate(BaseModel):
    period_start: date
    period_end: date
    total_income: int = Field(default=0, ge=0)
    salary_income: int = Field(default=0, ge=0)
    freelance_income: int = Field(default=0, ge=0)
    investment_income: int = Field(default=0, ge=0)
    other_income: int = Field(default=0, ge=0)
    total_expenses: int = Field(default=0, ge=0)
    fixed_expenses: int = Field(default=0, ge=0)
    variable_expenses: int = Field(default=0, ge=0)
    debt_payments: int = Field(default=0, ge=0)
    investment_contributions: int = Field(default=0, ge=0)
    net_savings: int = Field(default=0, ge=0)
    savings_rate: Decimal = Field(default=Decimal("0"), ge=0)
    total_debt_balance: int = Field(default=0, ge=0)
    debt_paid_this_month: int = Field(default=0, ge=0)
    total_investment_value: int = Field(default=0, ge=0)
    investment_returns: int = Field(default=0, ge=0)
    net_worth: int = Field(default=0, ge=0)
    net_worth_change: int = Field(default=0)
    is_closed: bool = False
    closed_at: Optional[datetime] = None
    notes: Optional[str] = None


class MonthCloseUpdate(BaseModel):
    period_start: Optional[date] = None
    period_end: Optional[date] = None
    total_income: Optional[int] = Field(default=None, ge=0)
    salary_income: Optional[int] = Field(default=None, ge=0)
    freelance_income: Optional[int] = Field(default=None, ge=0)
    investment_income: Optional[int] = Field(default=None, ge=0)
    other_income: Optional[int] = Field(default=None, ge=0)
    total_expenses: Optional[int] = Field(default=None, ge=0)
    fixed_expenses: Optional[int] = Field(default=None, ge=0)
    variable_expenses: Optional[int] = Field(default=None, ge=0)
    debt_payments: Optional[int] = Field(default=None, ge=0)
    investment_contributions: Optional[int] = Field(default=None, ge=0)
    net_savings: Optional[int] = Field(default=None, ge=0)
    savings_rate: Optional[Decimal] = Field(default=None, ge=0)
    total_debt_balance: Optional[int] = Field(default=None, ge=0)
    debt_paid_this_month: Optional[int] = Field(default=None, ge=0)
    total_investment_value: Optional[int] = Field(default=None, ge=0)
    investment_returns: Optional[int] = Field(default=None, ge=0)
    net_worth: Optional[int] = Field(default=None, ge=0)
    net_worth_change: Optional[int] = None
    is_closed: Optional[bool] = None
    closed_at: Optional[datetime] = None
    notes: Optional[str] = None


class MonthCloseRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    period_start: date
    period_end: date
    total_income: int
    salary_income: int
    freelance_income: int
    investment_income: int
    other_income: int
    total_expenses: int
    fixed_expenses: int
    variable_expenses: int
    debt_payments: int
    investment_contributions: int
    net_savings: int
    savings_rate: Decimal
    total_debt_balance: int
    debt_paid_this_month: int
    total_investment_value: int
    investment_returns: int
    net_worth: int
    net_worth_change: int
    is_closed: bool
    closed_at: Optional[datetime]
    notes: Optional[str]
    created_at: datetime
    updated_at: datetime


@router.post(
    "", response_model=MonthCloseRead, status_code=status.HTTP_201_CREATED
)
async def create_month_close(
    data: MonthCloseCreate,
    current_user: CurrentUser,
    repo: MonthCloseRepoDep,
) -> MonthCloseRead:
    """Crea un nuevo cierre mensual."""
    service = MonthCloseService(repo)
    try:
        domain = await service.add_month_close(
            user_id=current_user.id,
            period_start=data.period_start,
            period_end=data.period_end,
            total_income=data.total_income,
            salary_income=data.salary_income,
            freelance_income=data.freelance_income,
            investment_income=data.investment_income,
            other_income=data.other_income,
            total_expenses=data.total_expenses,
            fixed_expenses=data.fixed_expenses,
            variable_expenses=data.variable_expenses,
            debt_payments=data.debt_payments,
            investment_contributions=data.investment_contributions,
            net_savings=data.net_savings,
            savings_rate=data.savings_rate,
            total_debt_balance=data.total_debt_balance,
            debt_paid_this_month=data.debt_paid_this_month,
            total_investment_value=data.total_investment_value,
            investment_returns=data.investment_returns,
            net_worth=data.net_worth,
            net_worth_change=data.net_worth_change,
            is_closed=data.is_closed,
            closed_at=data.closed_at,
            notes=data.notes,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)
        )
    return MonthCloseRead.model_validate(domain)


@router.get("/by_period", response_model=MonthCloseRead)
async def get_month_close_by_period(
    current_user: CurrentUser,
    repo: MonthCloseRepoDep,
    period_start: date = Query(...),
) -> MonthCloseRead:
    """Obtiene el cierre mensual de un período (fecha de inicio)."""
    service = MonthCloseService(repo)
    domain = await service.get_month_close_by_period(current_user.id, period_start)
    if domain is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Cierre mensual no encontrado",
        )
    return MonthCloseRead.model_validate(domain)


@router.get("/monthly", response_model=MonthCloseRead | None)
async def get_monthly_month_close(
    current_user: CurrentUser,
    repo: MonthCloseRepoDep,
    year: Annotated[int, Query(ge=1)],
    month: Annotated[int, Query(ge=1, le=12)],
) -> MonthCloseRead | None:
    """Obtiene el cierre mensual de un año/mes."""
    service = MonthCloseService(repo)
    domain = await service.get_monthly_month_close(current_user.id, year, month)
    if domain is None:
        return None
    return MonthCloseRead.model_validate(domain)


@router.get("/recent", response_model=list[MonthCloseRead])
async def list_recent_month_closes(
    current_user: CurrentUser,
    repo: MonthCloseRepoDep,
    limit: Annotated[int, Query(ge=1, le=50)] = 12,
) -> list[MonthCloseRead]:
    """Lista los cierres mensuales más recientes."""
    service = MonthCloseService(repo)
    domains = await service.get_recent_month_closes(current_user.id, limit)
    return [MonthCloseRead.model_validate(d) for d in domains]


@router.get("/net_worth_history", response_model=list[MonthCloseRead])
async def net_worth_history(
    current_user: CurrentUser,
    repo: MonthCloseRepoDep,
    months: Annotated[int, Query(ge=1, le=60)] = 12,
) -> list[MonthCloseRead]:
    """Historial de patrimonio neto de los últimos meses."""
    service = MonthCloseService(repo)
    domains = await service.get_net_worth_history(current_user.id, months)
    return [MonthCloseRead.model_validate(d) for d in domains]


@router.get("/{month_close_id}", response_model=MonthCloseRead)
async def get_month_close(
    month_close_id: int,
    current_user: CurrentUser,
    repo: MonthCloseRepoDep,
) -> MonthCloseRead:
    """Obtiene un cierre mensual por su ID."""
    service = MonthCloseService(repo)
    domain = await service.get_month_close(month_close_id)
    if domain is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Cierre mensual no encontrado",
        )
    return MonthCloseRead.model_validate(domain)


@router.patch("/{month_close_id}", response_model=MonthCloseRead)
async def update_month_close(
    month_close_id: int,
    data: MonthCloseUpdate,
    current_user: CurrentUser,
    repo: MonthCloseRepoDep,
) -> MonthCloseRead:
    """Actualiza un cierre mensual parcialmente."""
    service = MonthCloseService(repo)
    existing = await service.get_month_close(month_close_id)
    if existing is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Cierre mensual no encontrado",
        )
    try:
        domain = await service.update_month_close(
            month_close_id, **data.model_dump(exclude_unset=True)
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)
        )
    if domain is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Cierre mensual no encontrado",
        )
    return MonthCloseRead.model_validate(domain)


@router.delete("/{month_close_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_month_close(
    month_close_id: int,
    current_user: CurrentUser,
    repo: MonthCloseRepoDep,
) -> None:
    """Elimina un cierre mensual."""
    service = MonthCloseService(repo)
    deleted = await service.delete_month_close(month_close_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Cierre mensual no encontrado",
        )
