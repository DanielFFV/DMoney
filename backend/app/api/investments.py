"""
Router de inversiones (Task 2.3).

Endpoints montados bajo /api/v1/investments.
Router fino: solo validación, delega en InvestmentService.
"""

from datetime import date, datetime
from decimal import Decimal
from typing import Annotated, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, ConfigDict, Field

from app.api.dependencies import CurrentUser, InvestmentRepoDep
from app.services.investment_service import InvestmentService

router = APIRouter()


class InvestmentCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    institution: str = Field(min_length=1, max_length=200)
    investment_type: str = Field(min_length=1, max_length=100)
    invested_amount: int = Field(gt=0, description="Monto invertido en COP")
    current_value: int = Field(ge=0, description="Valor actual en COP")
    start_date: date
    ea_return: Optional[Decimal] = Field(default=None, ge=0, le=1)
    mv_return: Optional[Decimal] = Field(default=None, ge=0, le=1)
    maturity_date: Optional[date] = None
    is_liquid: bool = True
    notes: Optional[str] = None


class InvestmentUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=200)
    institution: Optional[str] = Field(default=None, min_length=1, max_length=200)
    investment_type: Optional[str] = Field(default=None, min_length=1, max_length=100)
    invested_amount: Optional[int] = Field(default=None, gt=0)
    current_value: Optional[int] = Field(default=None, ge=0)
    start_date: Optional[date] = None
    ea_return: Optional[Decimal] = Field(default=None, ge=0, le=1)
    mv_return: Optional[Decimal] = Field(default=None, ge=0, le=1)
    maturity_date: Optional[date] = None
    is_liquid: Optional[bool] = None
    notes: Optional[str] = None


class InvestmentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    name: str
    institution: str
    investment_type: str
    invested_amount: int
    current_value: int
    ea_return: Optional[Decimal]
    mv_return: Optional[Decimal]
    start_date: date
    maturity_date: Optional[date]
    last_valuation_date: Optional[date]
    is_active: bool
    is_liquid: bool
    total_returns: int
    notes: Optional[str]
    created_at: datetime
    updated_at: datetime


@router.post(
    "", response_model=InvestmentRead, status_code=status.HTTP_201_CREATED
)
async def create_investment(
    data: InvestmentCreate,
    current_user: CurrentUser,
    repo: InvestmentRepoDep,
) -> InvestmentRead:
    """Crea una nueva inversión."""
    service = InvestmentService(repo)
    try:
        domain = await service.add_investment(
            user_id=current_user.id,
            name=data.name,
            institution=data.institution,
            investment_type=data.investment_type,
            invested_amount=data.invested_amount,
            current_value=data.current_value,
            start_date=data.start_date,
            ea_return=data.ea_return,
            mv_return=data.mv_return,
            maturity_date=data.maturity_date,
            is_liquid=data.is_liquid,
            notes=data.notes,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)
        )
    return InvestmentRead.model_validate(domain)


@router.get("/monthly", response_model=list[InvestmentRead])
async def list_monthly_investments(
    current_user: CurrentUser,
    repo: InvestmentRepoDep,
    year: Annotated[int, Query(ge=1)],
    month: Annotated[int, Query(ge=1, le=12)],
) -> list[InvestmentRead]:
    """Lista las inversiones activas de un mes."""
    service = InvestmentService(repo)
    domains = await service.get_monthly_investments(current_user.id, year, month)
    return [InvestmentRead.model_validate(d) for d in domains]


@router.get("/active", response_model=list[InvestmentRead])
async def list_active_investments(
    current_user: CurrentUser,
    repo: InvestmentRepoDep,
) -> list[InvestmentRead]:
    """Lista todas las inversiones activas del usuario."""
    service = InvestmentService(repo)
    domains = await service.get_active_investments(current_user.id)
    return [InvestmentRead.model_validate(d) for d in domains]


@router.get("/total_value", response_model=int)
async def total_investment_value(
    current_user: CurrentUser,
    repo: InvestmentRepoDep,
) -> int:
    """Valor total de las inversiones del usuario."""
    service = InvestmentService(repo)
    return await service.get_total_investment_value(current_user.id)


@router.get("/{investment_id}", response_model=InvestmentRead)
async def get_investment(
    investment_id: int,
    current_user: CurrentUser,
    repo: InvestmentRepoDep,
) -> InvestmentRead:
    """Obtiene una inversión por su ID."""
    service = InvestmentService(repo)
    domain = await service.get_investment(investment_id)
    if domain is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Inversión no encontrada",
        )
    return InvestmentRead.model_validate(domain)


@router.patch("/{investment_id}", response_model=InvestmentRead)
async def update_investment(
    investment_id: int,
    data: InvestmentUpdate,
    current_user: CurrentUser,
    repo: InvestmentRepoDep,
) -> InvestmentRead:
    """Actualiza una inversión parcialmente."""
    service = InvestmentService(repo)
    existing = await service.get_investment(investment_id)
    if existing is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Inversión no encontrada",
        )
    try:
        domain = await service.update_investment(
            investment_id, **data.model_dump(exclude_unset=True)
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)
        )
    if domain is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Inversión no encontrada",
        )
    return InvestmentRead.model_validate(domain)


@router.delete("/{investment_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_investment(
    investment_id: int,
    current_user: CurrentUser,
    repo: InvestmentRepoDep,
) -> None:
    """Elimina una inversión."""
    service = InvestmentService(repo)
    deleted = await service.delete_investment(investment_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Inversión no encontrada",
        )
