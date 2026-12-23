"""Month Close model - Cierre mensual financiero."""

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


class MonthClose(Base):
    """Modelo para cierre mensual (resumen financiero del mes)."""

    __tablename__ = "month_closes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    # Período (primer y último día del mes)
    period_start: Mapped[date] = mapped_column(Date, nullable=False)
    period_end: Mapped[date] = mapped_column(Date, nullable=False)
    # Resumen de ingresos - COP como enteros
    total_income: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)
    salary_income: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)
    freelance_income: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)
    investment_income: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)
    other_income: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)
    # Resumen de gastos - COP como enteros
    total_expenses: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)
    fixed_expenses: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)
    variable_expenses: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)
    debt_payments: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)
    investment_contributions: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)
    # Ahorro e inversión
    net_savings: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)
    savings_rate: Mapped[Decimal] = mapped_column(Numeric(5, 2), default=0, nullable=False)  # %
    # Deudas
    total_debt_balance: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)
    debt_paid_this_month: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)
    # Inversiones
    total_investment_value: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)
    investment_returns: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)
    # Patrimonio neto
    net_worth: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)
    net_worth_change: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)
    # Estado
    is_closed: Mapped[bool] = mapped_column(default=False, nullable=False)
    closed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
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
            "user_id", "period_start", name="uq_month_close_user_period"
        ),
        Index("ix_month_closes_user_period", "user_id", "period_start"),
    )
