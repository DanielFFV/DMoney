"""
Router de flujo de caja (Task 2.3).

Endpoints montados bajo /api/v1/cash_flow.
Router fino: solo validación, delega en CashFlowService.
"""

from datetime import date, datetime
from typing import Annotated, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, ConfigDict, Field

from app.api.dependencies import CurrentUser, CashFlowRepoDep
from app.services.cash_flow_service import CashFlowService

router = APIRouter()


class CashFlowCreate(BaseModel):
    projection_date: date
    flow_type: str = Field(min_length=1, max_length=50)
    category: str = Field(min_length=1, max_length=100)
    description: str = Field(min_length=1, max_length=200)
    amount: int = Field(description="Monto en COP (positivo entrada, negativo salida)")
    running_balance: int = Field(description="Saldo corriente en COP")
    is_projected: bool = True
    is_confirmed: bool = False
    confirmed_at: Optional[datetime] = None
    source_type: Optional[str] = Field(default=None, max_length=100)
    source_id: Optional[int] = Field(default=None, ge=1)
    notes: Optional[str] = None


class CashFlowUpdate(BaseModel):
    projection_date: Optional[date] = None
    flow_type: Optional[str] = Field(default=None, min_length=1, max_length=50)
    category: Optional[str] = Field(default=None, min_length=1, max_length=100)
    description: Optional[str] = Field(default=None, min_length=1, max_length=200)
    amount: Optional[int] = None
    running_balance: Optional[int] = None
    is_projected: Optional[bool] = None
    is_confirmed: Optional[bool] = None
    confirmed_at: Optional[datetime] = None
    source_type: Optional[str] = Field(default=None, max_length=100)
    source_id: Optional[int] = Field(default=None, ge=1)
    notes: Optional[str] = None


class CashFlowRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    projection_date: date
    flow_type: str
    category: str
    description: str
    amount: int
    running_balance: int
    is_projected: bool
    is_confirmed: bool
    confirmed_at: Optional[datetime]
    source_type: Optional[str]
    source_id: Optional[int]
    notes: Optional[str]
    created_at: datetime
    updated_at: datetime


@router.post("", response_model=CashFlowRead, status_code=status.HTTP_201_CREATED)
async def create_cash_flow(
    data: CashFlowCreate,
    current_user: CurrentUser,
    repo: CashFlowRepoDep,
) -> CashFlowRead:
    """Crea un nuevo registro de flujo de caja."""
    service = CashFlowService(repo)
    try:
        domain = await service.add_cash_flow(
            user_id=current_user.id,
            projection_date=data.projection_date,
            flow_type=data.flow_type,
            category=data.category,
            description=data.description,
            amount=data.amount,
            running_balance=data.running_balance,
            is_projected=data.is_projected,
            is_confirmed=data.is_confirmed,
            confirmed_at=data.confirmed_at,
            source_type=data.source_type,
            source_id=data.source_id,
            notes=data.notes,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)
        )
    return CashFlowRead.model_validate(domain)


@router.get("/monthly", response_model=list[CashFlowRead])
async def list_monthly_cash_flows(
    current_user: CurrentUser,
    repo: CashFlowRepoDep,
    year: Annotated[int, Query(ge=1)],
    month: Annotated[int, Query(ge=1, le=12)],
) -> list[CashFlowRead]:
    """Lista los flujos de caja de un mes."""
    service = CashFlowService(repo)
    domains = await service.get_monthly_cash_flows(current_user.id, year, month)
    return [CashFlowRead.model_validate(d) for d in domains]


@router.get("", response_model=list[CashFlowRead])
async def list_cash_flows_by_range(
    current_user: CurrentUser,
    repo: CashFlowRepoDep,
    start_date: date = Query(...),
    end_date: date = Query(...),
) -> list[CashFlowRead]:
    """Lista flujos de caja en un rango de fechas."""
    service = CashFlowService(repo)
    domains = await service.get_cash_flows_by_date_range(
        current_user.id, start_date, end_date
    )
    return [CashFlowRead.model_validate(d) for d in domains]


@router.get("/latest_balance", response_model=int)
async def latest_balance(
    current_user: CurrentUser,
    repo: CashFlowRepoDep,
) -> int:
    """Último saldo corriente del usuario."""
    service = CashFlowService(repo)
    return await service.get_latest_balance(current_user.id)


@router.get("/{cash_flow_id}", response_model=CashFlowRead)
async def get_cash_flow(
    cash_flow_id: int,
    current_user: CurrentUser,
    repo: CashFlowRepoDep,
) -> CashFlowRead:
    """Obtiene un flujo de caja por su ID."""
    service = CashFlowService(repo)
    domain = await service.get_cash_flow(cash_flow_id)
    if domain is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Flujo de caja no encontrado",
        )
    return CashFlowRead.model_validate(domain)


@router.patch("/{cash_flow_id}", response_model=CashFlowRead)
async def update_cash_flow(
    cash_flow_id: int,
    data: CashFlowUpdate,
    current_user: CurrentUser,
    repo: CashFlowRepoDep,
) -> CashFlowRead:
    """Actualiza un flujo de caja parcialmente."""
    service = CashFlowService(repo)
    existing = await service.get_cash_flow(cash_flow_id)
    if existing is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Flujo de caja no encontrado",
        )
    try:
        domain = await service.update_cash_flow(
            cash_flow_id, **data.model_dump(exclude_unset=True)
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)
        )
    if domain is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Flujo de caja no encontrado",
        )
    return CashFlowRead.model_validate(domain)


@router.delete("/{cash_flow_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_cash_flow(
    cash_flow_id: int,
    current_user: CurrentUser,
    repo: CashFlowRepoDep,
) -> None:
    """Elimina un flujo de caja."""
    service = CashFlowService(repo)
    deleted = await service.delete_cash_flow(cash_flow_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Flujo de caja no encontrado",
        )
