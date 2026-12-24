"""
Payslip service - thin over PayslipRepository with business logic validation.
"""

from collections.abc import Sequence
from datetime import date
from typing import Any

from app.repositories.protocols import Payslip, PayslipRepository


class PayslipService:
    """Service for payslip operations."""

    def __init__(self, repo: PayslipRepository) -> None:
        self._repo = repo

    async def add_payslip(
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
        employer_nit: str | None = None,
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
        gmail_message_id: str | None = None,
        content_hash: str | None = None,
        parser_version: str = "v1",
        llm_used: bool = False,
        validation_status: str = "pending",
        notes: str | None = None,
    ) -> Payslip:
        """Add a new payslip record with validation."""
        if not employer_name or not employer_name.strip():
            raise ValueError("employer_name is required")
        if basic_salary < 0:
            raise ValueError("basic_salary must be non-negative")
        if total_earnings < 0:
            raise ValueError("total_earnings must be non-negative")
        if total_deductions < 0:
            raise ValueError("total_deductions must be non-negative")
        if net_payment < 0:
            raise ValueError("net_payment must be non-negative")
        if period_end < period_start:
            raise ValueError("period_end must be after period_start")

        return await self._repo.add(
            user_id=user_id,
            period_start=period_start,
            period_end=period_end,
            payment_date=payment_date,
            employer_name=employer_name.strip(),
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

    async def get_payslip(self, payslip_id: int, user_id: int) -> Payslip | None:
        """Get payslip by ID, only if it belongs to the given user."""
        domain = await self._repo.get_by_id(payslip_id)
        if domain is None or domain.user_id != user_id:
            return None
        return domain

    async def get_monthly_payslips(
        self, user_id: int, year: int, month: int
    ) -> Sequence[Payslip]:
        """Get all payslips for a specific month."""
        return await self._repo.get_monthly(user_id, year, month)

    async def get_payslip_by_period_employer(
        self,
        user_id: int,
        period_start: date,
        period_end: date,
        employer_name: str,
    ) -> Payslip | None:
        """Get payslip for a specific period and employer."""
        return await self._repo.get_by_period_employer(
            user_id, period_start, period_end, employer_name
        )

    async def update_payslip(
        self, payslip_id: int, user_id: int, **kwargs: dict[str, Any]
    ) -> Payslip | None:
        """Update a payslip record, only if it belongs to the given user."""
        existing = await self._repo.get_by_id(payslip_id)
        if existing is None or existing.user_id != user_id:
            return None
        return await self._repo.update(payslip_id, **kwargs)

    async def delete_payslip(
        self, payslip_id: int, user_id: int, **kwargs: dict[str, Any]
    ) -> bool:
        """Delete a payslip record, only if it belongs to the given user."""
        existing = await self._repo.get_by_id(payslip_id)
        if existing is None or existing.user_id != user_id:
            return False
        return await self._repo.delete(payslip_id)

    async def get_total_net(
        self, user_id: int, start_date: date, end_date: date
    ) -> int:
        """Get total net payment for a date range."""
        return await self._repo.get_total_net(user_id, start_date, end_date)
