"""
Router de presupuestos (Task 2.3).

Endpoints montados bajo /api/v1/budgets.
Router fino: solo validación, delega en BudgetService.
"""

from datetime import date, datetime
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status
from pydantic import BaseModel, ConfigDict, Field

from app.api.dependencies import BudgetRepoDep, CurrentUser
from app.services.budget_service import BudgetService

router = APIRouter()


class BudgetCreate(BaseModel):
    period_start: date
    period_end: date
    category: str = Field(min_length=1, max_length=100)
    allocated_amount: int = Field(gt=0, description="Monto asignado en COP")
    subcategory: str | None = Field(default=None, max_length=100)
    alert_threshold_pct: int = Field(default=80, ge=0, le=100)
    notes: str | None = None


class BudgetUpdate(BaseModel):
    period_start: date | None = None
    period_end: date | None = None
    category: str | None = Field(default=None, min_length=1, max_length=100)
    allocated_amount: int | None = Field(default=None, gt=0)
    subcategory: str | None = Field(default=None, max_length=100)
    alert_threshold_pct: int | None = Field(default=None, ge=0, le=100)
    notes: str | None = None


class BudgetRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    period_start: date
    period_end: date
    category: str
    subcategory: str | None
    allocated_amount: int
    spent_amount: int
    alert_threshold_pct: int
    alert_triggered: bool
    notes: str | None
    created_at: datetime
    updated_at: datetime


@router.post("", response_model=BudgetRead, status_code=status.HTTP_201_CREATED)
async def create_budget(
    data: BudgetCreate,
    current_user: CurrentUser,
    repo: BudgetRepoDep,
) -> BudgetRead:
    """Crea un nuevo presupuesto."""
    service = BudgetService(repo)
    try:
        domain = await service.add_budget(
            user_id=current_user.id,
            period_start=data.period_start,
            period_end=data.period_end,
            category=data.category,
            allocated_amount=data.allocated_amount,
            subcategory=data.subcategory,
            alert_threshold_pct=data.alert_threshold_pct,
            notes=data.notes,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)
        )
    return BudgetRead.model_validate(domain)


@router.get("/monthly", response_model=list[BudgetRead])
async def list_monthly_budgets(
    current_user: CurrentUser,
    repo: BudgetRepoDep,
    year: Annotated[int, Query(ge=1)],
    month: Annotated[int, Query(ge=1, le=12)],
) -> list[BudgetRead]:
    """Lista los presupuestos de un mes."""
    service = BudgetService(repo)
    domains = await service.get_monthly_budgets(current_user.id, year, month)
    return [BudgetRead.model_validate(d) for d in domains]


@router.get("/total_allocated", response_model=int)
async def total_allocated_budget(
    current_user: CurrentUser,
    repo: BudgetRepoDep,
    period_start: date = Query(...),
    period_end: date = Query(...),
) -> int:
    """Total asignado en un rango de períodos."""
    service = BudgetService(repo)
    return await service.get_total_allocated(
        current_user.id, period_start, period_end
    )


@router.get("/{budget_id}", response_model=BudgetRead)
async def get_budget(
    budget_id: int,
    current_user: CurrentUser,
    repo: BudgetRepoDep,
) -> BudgetRead:
    """Obtiene un presupuesto por su ID."""
    service = BudgetService(repo)
    domain = await service.get_budget(budget_id, current_user.id)
    if domain is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Presupuesto no encontrado",
        )
    return BudgetRead.model_validate(domain)


@router.patch("/{budget_id}", response_model=BudgetRead)
async def update_budget(
    budget_id: int,
    data: BudgetUpdate,
    current_user: CurrentUser,
    repo: BudgetRepoDep,
) -> BudgetRead:
    """Actualiza un presupuesto parcialmente."""
    service = BudgetService(repo)
    existing = await service.get_budget(budget_id, current_user.id)
    if existing is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Presupuesto no encontrado",
        )
    try:
        domain = await service.update_budget(
            budget_id, current_user.id, **data.model_dump(exclude_unset=True)
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)
        )
    if domain is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Presupuesto no encontrado",
        )
    return BudgetRead.model_validate(domain)


@router.delete("/{budget_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_budget(
    budget_id: int,
    current_user: CurrentUser,
    repo: BudgetRepoDep,
) -> None:
    """Elimina un presupuesto."""
    service = BudgetService(repo)
    deleted = await service.delete_budget(budget_id, current_user.id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Presupuesto no encontrado",
        )
