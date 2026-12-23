"""Payslip model - Desprendibles de nómina (Colombia)."""

from datetime import date, datetime
from decimal import Decimal
from typing import Optional

from sqlalchemy import (
    BigInteger,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class Payslip(Base):
    """Modelo para desprendibles de nómina colombianos."""

    __tablename__ = "payslips"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    # Período
    period_start: Mapped[date] = mapped_column(Date, nullable=False)
    period_end: Mapped[date] = mapped_column(Date, nullable=False)
    payment_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    # Empleador
    employer_name: Mapped[str] = mapped_column(String(200), nullable=False)
    employer_nit: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    # Devengados (ingresos) - todos en COP como enteros
    basic_salary: Mapped[int] = mapped_column(BigInteger, nullable=False)
    transport_allowance: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)
    overtime_day: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)
    overtime_night: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)
    overtime_holiday: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)
    bonus: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)
    commissions: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)
    other_earnings: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)
    total_earnings: Mapped[int] = mapped_column(BigInteger, nullable=False)
    # Deducciones - todos en COP como enteros
    health_contribution: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)  # 4%
    pension_contribution: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)  # 4%
    solidarity_pension_fund: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)  # 1-2% si >4 SMLMV
    withholding_tax: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)  # Retefuente
    union_dues: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)
    loan_installments: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)
    other_deductions: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)
    total_deductions: Mapped[int] = mapped_column(BigInteger, nullable=False)
    # Neto
    net_payment: Mapped[int] = mapped_column(BigInteger, nullable=False)
    # Auxilio de transporte (para validar contra SMLMV)
    smmlv_value: Mapped[int] = mapped_column(BigInteger, nullable=False)
    aux_transporte_value: Mapped[int] = mapped_column(BigInteger, nullable=False)
    uvt_value: Mapped[int] = mapped_column(BigInteger, nullable=False)
    # Días laborados
    days_worked: Mapped[int] = mapped_column(Integer, nullable=False)
    # Archivo origen
    gmail_message_id: Mapped[Optional[str]] = mapped_column(
        String(255), nullable=True, index=True
    )
    content_hash: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    parser_version: Mapped[str] = mapped_column(String(20), default="v1", nullable=False)
    llm_used: Mapped[bool] = mapped_column(default=False, nullable=False)
    validation_status: Mapped[str] = mapped_column(
        String(20), default="pending", nullable=False
    )  # pending, valid, invalid, needs_review
    # Metadatos
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    __table_args__ = (
        UniqueConstraint(
            "user_id", "period_start", "period_end", "employer_name",
            name="uq_payslip_user_period_employer"
        ),
        UniqueConstraint(
            "user_id", "gmail_message_id", name="uq_payslip_gmail_message"
        ),
        Index("ix_payslips_user_payment", "user_id", "payment_date"),
    )
