"""
Router de facturas (Task 2.3).

Endpoints montados bajo /api/v1/bills.
Router fino: solo validación, delega en BillService.
"""

from datetime import date, datetime
from typing import Annotated, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, ConfigDict, Field

from app.api.dependencies import CurrentUser, BillRepoDep
from app.services.bill_service import BillService

router = APIRouter()


class BillCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    provider: str = Field(min_length=1, max_length=200)
    bill_type: str = Field(min_length=1, max_length=100)
    amount: int = Field(gt=0, description="Monto de la factura en COP")
    billing_cycle_start: date
    billing_cycle_end: date
    due_date: date
    frequency: str = Field(default="monthly", max_length=50)
    currency: str = Field(default="COP", max_length=3)
    is_active: bool = True
    payment_method: Optional[str] = Field(default=None, max_length=100)
    auto_pay: bool = False
    reminder_days_before: int = Field(default=3, ge=0)
    gmail_message_id: Optional[str] = Field(default=None, max_length=255)
    content_hash: Optional[str] = Field(default=None, max_length=64)
    notes: Optional[str] = None


class BillUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=200)
    provider: Optional[str] = Field(default=None, min_length=1, max_length=200)
    bill_type: Optional[str] = Field(default=None, min_length=1, max_length=100)
    amount: Optional[int] = Field(default=None, gt=0)
    billing_cycle_start: Optional[date] = None
    billing_cycle_end: Optional[date] = None
    due_date: Optional[date] = None
    frequency: Optional[str] = Field(default=None, max_length=50)
    currency: Optional[str] = Field(default=None, max_length=3)
    is_active: Optional[bool] = None
    payment_method: Optional[str] = Field(default=None, max_length=100)
    auto_pay: Optional[bool] = None
    reminder_days_before: Optional[int] = Field(default=None, ge=0)
    notes: Optional[str] = None


class BillRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    name: str
    provider: str
    bill_type: str
    amount: int
    currency: str
    billing_cycle_start: date
    billing_cycle_end: date
    due_date: date
    frequency: str
    is_active: bool
    is_paid: bool
    paid_at: Optional[datetime]
    paid_amount: Optional[int]
    payment_method: Optional[str]
    auto_pay: bool
    reminder_days_before: int
    reminder_sent: bool
    gmail_message_id: Optional[str]
    content_hash: Optional[str]
    notes: Optional[str]
    created_at: datetime
    updated_at: datetime


@router.post("", response_model=BillRead, status_code=status.HTTP_201_CREATED)
async def create_bill(
    data: BillCreate,
    current_user: CurrentUser,
    repo: BillRepoDep,
) -> BillRead:
    """Crea una nueva factura."""
    service = BillService(repo)
    try:
        domain = await service.add_bill(
            user_id=current_user.id,
            name=data.name,
            provider=data.provider,
            bill_type=data.bill_type,
            amount=data.amount,
            billing_cycle_start=data.billing_cycle_start,
            billing_cycle_end=data.billing_cycle_end,
            due_date=data.due_date,
            frequency=data.frequency,
            currency=data.currency,
            is_active=data.is_active,
            payment_method=data.payment_method,
            auto_pay=data.auto_pay,
            reminder_days_before=data.reminder_days_before,
            gmail_message_id=data.gmail_message_id,
            content_hash=data.content_hash,
            notes=data.notes,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)
        )
    return BillRead.model_validate(domain)


@router.get("/monthly", response_model=list[BillRead])
async def list_monthly_bills(
    current_user: CurrentUser,
    repo: BillRepoDep,
    year: Annotated[int, Query(ge=1)],
    month: Annotated[int, Query(ge=1, le=12)],
) -> list[BillRead]:
    """Lista las facturas de un mes."""
    service = BillService(repo)
    domains = await service.get_monthly_bills(current_user.id, year, month)
    return [BillRead.model_validate(d) for d in domains]


@router.get("/upcoming", response_model=list[BillRead])
async def list_upcoming_bills(
    current_user: CurrentUser,
    repo: BillRepoDep,
    days: Annotated[int, Query(ge=1)] = 30,
) -> list[BillRead]:
    """Lista facturas próximas a vencer dentro de los días indicados."""
    service = BillService(repo)
    domains = await service.get_upcoming_bills(current_user.id, days)
    return [BillRead.model_validate(d) for d in domains]


@router.get("/active", response_model=list[BillRead])
async def list_active_bills(
    current_user: CurrentUser,
    repo: BillRepoDep,
) -> list[BillRead]:
    """Lista todas las facturas activas del usuario."""
    service = BillService(repo)
    domains = await service.get_active_bills(current_user.id)
    return [BillRead.model_validate(d) for d in domains]


@router.get("/total_due", response_model=int)
async def total_due(
    current_user: CurrentUser,
    repo: BillRepoDep,
    start_date: date = Query(...),
    end_date: date = Query(...),
) -> int:
    """Total a vencer en un rango de fechas."""
    service = BillService(repo)
    return await service.get_total_due(current_user.id, start_date, end_date)


@router.get("/{bill_id}", response_model=BillRead)
async def get_bill(
    bill_id: int,
    current_user: CurrentUser,
    repo: BillRepoDep,
) -> BillRead:
    """Obtiene una factura por su ID."""
    service = BillService(repo)
    domain = await service.get_bill(bill_id)
    if domain is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Factura no encontrada"
        )
    return BillRead.model_validate(domain)


@router.patch("/{bill_id}", response_model=BillRead)
async def update_bill(
    bill_id: int,
    data: BillUpdate,
    current_user: CurrentUser,
    repo: BillRepoDep,
) -> BillRead:
    """Actualiza una factura parcialmente."""
    service = BillService(repo)
    existing = await service.get_bill(bill_id)
    if existing is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Factura no encontrada"
        )
    try:
        domain = await service.update_bill(
            bill_id, **data.model_dump(exclude_unset=True)
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)
        )
    if domain is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Factura no encontrada"
        )
    return BillRead.model_validate(domain)


@router.delete("/{bill_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_bill(
    bill_id: int,
    current_user: CurrentUser,
    repo: BillRepoDep,
) -> None:
    """Elimina una factura."""
    service = BillService(repo)
    deleted = await service.delete_bill(bill_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Factura no encontrada"
        )
