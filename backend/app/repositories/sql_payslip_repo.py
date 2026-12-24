"""
SQL Implementation of PayslipRepository.

Uses SQLAlchemy 2.0 select() for queries.
Returns domain models, not ORM models.
"""

from datetime import date
from typing import Optional, Sequence

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.payslip import Payslip as PayslipModel
from app.repositories.protocols import PayslipRepository, Payslip


class SQLPayslipRepo(PayslipRepository):
    """SQLAlchemy implementation of PayslipRepository."""

    def __init__(self, session: AsyncSession):
        self.session = session

    def _to_domain(self, model: PayslipModel) -> Payslip:
        """Convert ORM model to domain model."""
        return Payslip(
            id=model.id,
            user_id=model.user_id,
            period_start=model.period_start,
            period_end=model.period_end,
            payment_date=model.payment_date,
            employer_name=model.employer_name,
            employer_nit=model.employer_nit,
            basic_salary=model.basic_salary,
            transport_allowance=model.transport_allowance,
            overtime_day=model.overtime_day,
            overtime_night=model.overtime_night,
            overtime_holiday=model.overtime_holiday,
            bonus=model.bonus,
            commissions=model.commissions,
            other_earnings=model.other_earnings,
            total_earnings=model.total_earnings,
            health_contribution=model.health_contribution,
            pension_contribution=model.pension_contribution,
            solidarity_pension_fund=model.solidarity_pension_fund,
            withholding_tax=model.withholding_tax,
            union_dues=model.union_dues,
            loan_installments=model.loan_installments,
            other_deductions=model.other_deductions,
            total_deductions=model.total_deductions,
            net_payment=model.net_payment,
            smmlv_value=model.smmlv_value,
            aux_transporte_value=model.aux_transporte_value,
            uvt_value=model.uvt_value,
            days_worked=model.days_worked,
            gmail_message_id=model.gmail_message_id,
            content_hash=model.content_hash,
            parser_version=model.parser_version,
            llm_used=model.llm_used,
            validation_status=model.validation_status,
            notes=model.notes,
            created_at=model.created_at,
            updated_at=model.updated_at,
        )

    async def add(
        self,
        user_id: int,
        period_start: date,
        period_end: date,
        payment_date: date,
        employer_name: str,
        basic_salary: int,
        transport_allowance: int,
        total_earnings: int,
        health_contribution: int,
        pension_contribution: int,
        total_deductions: int,
        net_payment: int,
        smmlv_value: int,
        aux_transporte_value: int,
        uvt_value: int,
        days_worked: int,
        employer_nit: Optional[str] = None,
        overtime_day: int = 0,
        overtime_night: int = 0,
        overtime_holiday: int = 0,
        bonus: int = 0,
        commissions: int = 0,
        other_earnings: int = 0,
        solidarity_pension_fund: int = 0,
        withholding_tax: int = 0,
        union_dues: int = 0,
        loan_installments: int = 0,
        other_deductions: int = 0,
        gmail_message_id: Optional[str] = None,
        content_hash: Optional[str] = None,
        parser_version: str = "v1",
        llm_used: bool = False,
        validation_status: str = "pending",
        notes: Optional[str] = None,
    ) -> Payslip:
        """Add a new payslip record."""
        payslip = PayslipModel(
            user_id=user_id,
            period_start=period_start,
            period_end=period_end,
            payment_date=payment_date,
            employer_name=employer_name,
            employer_nit=employer_nit,
            basic_salary=basic_salary,
            transport_allowance=transport_allowance,
            overtime_day=overtime_day,
            overtime_night=overtime_night,
            overtime_holiday=overtime_holiday,
            bonus=bonus,
            commissions=commissions,
            other_earnings=other_earnings,
            total_earnings=total_earnings,
            health_contribution=health_contribution,
            pension_contribution=pension_contribution,
            solidarity_pension_fund=solidarity_pension_fund,
            withholding_tax=withholding_tax,
            union_dues=union_dues,
            loan_installments=loan_installments,
            other_deductions=other_deductions,
            total_deductions=total_deductions,
            net_payment=net_payment,
            smmlv_value=smmlv_value,
            aux_transporte_value=aux_transporte_value,
            uvt_value=uvt_value,
            days_worked=days_worked,
            gmail_message_id=gmail_message_id,
            content_hash=content_hash,
            parser_version=parser_version,
            llm_used=llm_used,
            validation_status=validation_status,
            notes=notes,
        )

        self.session.add(payslip)
        await self.session.flush()
        await self.session.refresh(payslip)

        return self._to_domain(payslip)

    async def get_by_id(self, payslip_id: int) -> Optional[Payslip]:
        """Get payslip by ID."""
        stmt = select(PayslipModel).where(PayslipModel.id == payslip_id)
        result = await self.session.execute(stmt)
        model = result.scalar_one_or_none()

        if model is None:
            return None

        return self._to_domain(model)

    async def get_monthly(self, user_id: int, year: int, month: int) -> Sequence[Payslip]:
        """Get all payslips for a specific month."""
        start_date = date(year, month, 1)
        if month == 12:
            end_date = date(year + 1, 1, 1)
        else:
            end_date = date(year, month + 1, 1)

        stmt = (
            select(PayslipModel)
            .where(
                PayslipModel.user_id == user_id,
                PayslipModel.payment_date >= start_date,
                PayslipModel.payment_date < end_date,
            )
            .order_by(PayslipModel.payment_date.desc())
        )

        result = await self.session.execute(stmt)
        models = result.scalars().all()

        return [self._to_domain(m) for m in models]

    async def get_by_period_employer(
        self,
        user_id: int,
        period_start: date,
        period_end: date,
        employer_name: str,
    ) -> Optional[Payslip]:
        """Get payslip for a specific period and employer."""
        stmt = select(PayslipModel).where(
            PayslipModel.user_id == user_id,
            PayslipModel.period_start == period_start,
            PayslipModel.period_end == period_end,
            PayslipModel.employer_name == employer_name,
        )

        result = await self.session.execute(stmt)
        model = result.scalar_one_or_none()

        if model is None:
            return None

        return self._to_domain(model)

    async def update(
        self,
        payslip_id: int,
        **kwargs,
    ) -> Optional[Payslip]:
        """Update a payslip record."""
        stmt = select(PayslipModel).where(PayslipModel.id == payslip_id)
        result = await self.session.execute(stmt)
        model = result.scalar_one_or_none()

        if model is None:
            return None

        allowed_fields = {
            "period_start",
            "period_end",
            "payment_date",
            "employer_name",
            "employer_nit",
            "basic_salary",
            "transport_allowance",
            "overtime_day",
            "overtime_night",
            "overtime_holiday",
            "bonus",
            "commissions",
            "other_earnings",
            "total_earnings",
            "health_contribution",
            "pension_contribution",
            "solidarity_pension_fund",
            "withholding_tax",
            "union_dues",
            "loan_installments",
            "other_deductions",
            "total_deductions",
            "net_payment",
            "smmlv_value",
            "aux_transporte_value",
            "uvt_value",
            "days_worked",
            "gmail_message_id",
            "content_hash",
            "parser_version",
            "llm_used",
            "validation_status",
            "notes",
        }

        for key, value in kwargs.items():
            if key in allowed_fields and hasattr(model, key):
                setattr(model, key, value)

        await self.session.flush()
        await self.session.refresh(model)

        return self._to_domain(model)

    async def delete(self, payslip_id: int) -> bool:
        """Delete a payslip record."""
        stmt = select(PayslipModel).where(PayslipModel.id == payslip_id)
        result = await self.session.execute(stmt)
        model = result.scalar_one_or_none()

        if model is None:
            return False

        await self.session.delete(model)
        await self.session.flush()

        return True

    async def get_total_net(
        self,
        user_id: int,
        start_date: date,
        end_date: date,
    ) -> int:
        """Get total net payment for a date range."""
        stmt = select(func.coalesce(func.sum(PayslipModel.net_payment), 0)).where(
            PayslipModel.user_id == user_id,
            PayslipModel.payment_date >= start_date,
            PayslipModel.payment_date <= end_date,
        )

        result = await self.session.execute(stmt)
        return result.scalar() or 0
