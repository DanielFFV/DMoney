"""
Router de nóminas (Task 2.3).

Endpoints montados bajo /api/v1/payslips.
Router fino: solo validación, delega en PayslipService.
"""

from datetime import date, datetime
from typing import Annotated, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, ConfigDict, Field

from app.api.dependencies import CurrentUser, PayslipRepoDep
from app.services.payslip_service import PayslipService

router = APIRouter()


class PayslipCreate(BaseModel):
    period_start: date
    period_end: date
    payment_date: date
    employer_name: str = Field(min_length=1, max_length=200)
    employer_nit: Optional[str] = Field(default=None, max_length=50)
    basic_salary: int = Field(ge=0, description="Salario básico en COP")
    transport_allowance: int = Field(ge=0, description="Auxilio transporte en COP")
    overtime_day: int = Field(default=0, ge=0)
    overtime_night: int = Field(default=0, ge=0)
    overtime_holiday: int = Field(default=0, ge=0)
    bonus: int = Field(default=0, ge=0)
    commissions: int = Field(default=0, ge=0)
    other_earnings: int = Field(default=0, ge=0)
    total_earnings: int = Field(ge=0, description="Total devengado en COP")
    health_contribution: int = Field(ge=0)
    pension_contribution: int = Field(ge=0)
    solidarity_pension_fund: int = Field(default=0, ge=0)
    withholding_tax: int = Field(default=0, ge=0)
    union_dues: int = Field(default=0, ge=0)
    loan_installments: int = Field(default=0, ge=0)
    other_deductions: int = Field(default=0, ge=0)
    total_deductions: int = Field(ge=0, description="Total deducido en COP")
    net_payment: int = Field(ge=0, description="Neto pagado en COP")
    smmlv_value: int = Field(ge=0, description="SMLMV vigente en COP")
    aux_transporte_value: int = Field(ge=0, description="Auxilio transporte vigente en COP")
    uvt_value: int = Field(ge=0, description="UVT vigente en COP")
    days_worked: int = Field(ge=0, le=31)
    gmail_message_id: Optional[str] = Field(default=None, max_length=255)
    content_hash: Optional[str] = Field(default=None, max_length=64)
    parser_version: str = Field(default="v1", max_length=20)
    llm_used: bool = False
    validation_status: str = Field(default="pending", max_length=50)
    notes: Optional[str] = None


class PayslipUpdate(BaseModel):
    period_start: Optional[date] = None
    period_end: Optional[date] = None
    payment_date: Optional[date] = None
    employer_name: Optional[str] = Field(default=None, min_length=1, max_length=200)
    employer_nit: Optional[str] = Field(default=None, max_length=50)
    basic_salary: Optional[int] = Field(default=None, ge=0)
    transport_allowance: Optional[int] = Field(default=None, ge=0)
    overtime_day: Optional[int] = Field(default=None, ge=0)
    overtime_night: Optional[int] = Field(default=None, ge=0)
    overtime_holiday: Optional[int] = Field(default=None, ge=0)
    bonus: Optional[int] = Field(default=None, ge=0)
    commissions: Optional[int] = Field(default=None, ge=0)
    other_earnings: Optional[int] = Field(default=None, ge=0)
    total_earnings: Optional[int] = Field(default=None, ge=0)
    health_contribution: Optional[int] = Field(default=None, ge=0)
    pension_contribution: Optional[int] = Field(default=None, ge=0)
    total_deductions: Optional[int] = Field(default=None, ge=0)
    net_payment: Optional[int] = Field(default=None, ge=0)
    smmlv_value: Optional[int] = Field(default=None, ge=0)
    aux_transporte_value: Optional[int] = Field(default=None, ge=0)
    uvt_value: Optional[int] = Field(default=None, ge=0)
    days_worked: Optional[int] = Field(default=None, ge=0, le=31)
    parser_version: Optional[str] = Field(default=None, max_length=20)
    llm_used: Optional[bool] = None
    validation_status: Optional[str] = Field(default=None, max_length=50)
    notes: Optional[str] = None


class PayslipRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    period_start: date
    period_end: date
    payment_date: date
    employer_name: str
    employer_nit: Optional[str]
    basic_salary: int
    transport_allowance: int
    overtime_day: int
    overtime_night: int
    overtime_holiday: int
    bonus: int
    commissions: int
    other_earnings: int
    total_earnings: int
    health_contribution: int
    pension_contribution: int
    solidarity_pension_fund: int
    withholding_tax: int
    union_dues: int
    loan_installments: int
    other_deductions: int
    total_deductions: int
    net_payment: int
    smmlv_value: int
    aux_transporte_value: int
    uvt_value: int
    days_worked: int
    gmail_message_id: Optional[str]
    content_hash: Optional[str]
    parser_version: str
    llm_used: bool
    validation_status: str
    notes: Optional[str]
    created_at: datetime
    updated_at: datetime


@router.post("", response_model=PayslipRead, status_code=status.HTTP_201_CREATED)
async def create_payslip(
    data: PayslipCreate,
    current_user: CurrentUser,
    repo: PayslipRepoDep,
) -> PayslipRead:
    """Crea una nueva nómina."""
    service = PayslipService(repo)
    try:
        domain = await service.add_payslip(
            user_id=current_user.id,
            period_start=data.period_start,
            period_end=data.period_end,
            payment_date=data.payment_date,
            employer_name=data.employer_name,
            employer_nit=data.employer_nit,
            basic_salary=data.basic_salary,
            transport_allowance=data.transport_allowance,
            overtime_day=data.overtime_day,
            overtime_night=data.overtime_night,
            overtime_holiday=data.overtime_holiday,
            bonus=data.bonus,
            commissions=data.commissions,
            other_earnings=data.other_earnings,
            total_earnings=data.total_earnings,
            health_contribution=data.health_contribution,
            pension_contribution=data.pension_contribution,
            solidarity_pension_fund=data.solidarity_pension_fund,
            withholding_tax=data.withholding_tax,
            union_dues=data.union_dues,
            loan_installments=data.loan_installments,
            other_deductions=data.other_deductions,
            total_deductions=data.total_deductions,
            net_payment=data.net_payment,
            smmlv_value=data.smmlv_value,
            aux_transporte_value=data.aux_transporte_value,
            uvt_value=data.uvt_value,
            days_worked=data.days_worked,
            gmail_message_id=data.gmail_message_id,
            content_hash=data.content_hash,
            parser_version=data.parser_version,
            llm_used=data.llm_used,
            validation_status=data.validation_status,
            notes=data.notes,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)
        )
    return PayslipRead.model_validate(domain)


@router.get("/monthly", response_model=list[PayslipRead])
async def list_monthly_payslips(
    current_user: CurrentUser,
    repo: PayslipRepoDep,
    year: Annotated[int, Query(ge=1)],
    month: Annotated[int, Query(ge=1, le=12)],
) -> list[PayslipRead]:
    """Lista las nóminas de un mes."""
    service = PayslipService(repo)
    domains = await service.get_monthly_payslips(current_user.id, year, month)
    return [PayslipRead.model_validate(d) for d in domains]


@router.get("/total_net", response_model=int)
async def total_net_payment(
    current_user: CurrentUser,
    repo: PayslipRepoDep,
    start_date: date = Query(...),
    end_date: date = Query(...),
) -> int:
    """Suma de pagos netos en un rango de fechas."""
    service = PayslipService(repo)
    return await service.get_total_net(current_user.id, start_date, end_date)


@router.get("/{payslip_id}", response_model=PayslipRead)
async def get_payslip(
    payslip_id: int,
    current_user: CurrentUser,
    repo: PayslipRepoDep,
) -> PayslipRead:
    """Obtiene una nómina por su ID."""
    service = PayslipService(repo)
    domain = await service.get_payslip(payslip_id)
    if domain is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Nómina no encontrada"
        )
    return PayslipRead.model_validate(domain)


@router.patch("/{payslip_id}", response_model=PayslipRead)
async def update_payslip(
    payslip_id: int,
    data: PayslipUpdate,
    current_user: CurrentUser,
    repo: PayslipRepoDep,
) -> PayslipRead:
    """Actualiza una nómina parcialmente."""
    service = PayslipService(repo)
    existing = await service.get_payslip(payslip_id)
    if existing is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Nómina no encontrada"
        )
    try:
        domain = await service.update_payslip(
            payslip_id, **data.model_dump(exclude_unset=True)
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)
        )
    if domain is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Nómina no encontrada"
        )
    return PayslipRead.model_validate(domain)


@router.delete("/{payslip_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_payslip(
    payslip_id: int,
    current_user: CurrentUser,
    repo: PayslipRepoDep,
) -> None:
    """Elimina una nómina."""
    service = PayslipService(repo)
    deleted = await service.delete_payslip(payslip_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Nómina no encontrada"
        )
