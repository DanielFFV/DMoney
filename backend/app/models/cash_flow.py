"""Cash Flow model - Flujo de caja proyectado."""

from datetime import date, datetime
from typing import Optional

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class CashFlow(Base):
    """Modelo para proyección de flujo de caja."""

    __tablename__ = "cash_flows"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    # Fecha de la proyección
    projection_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    # Tipo de flujo
    flow_type: Mapped[str] = mapped_column(
        String(20), nullable=False, index=True
    )  # income, expense, debt_payment, investment, bill, transfer
    # Categoría
    category: Mapped[str] = mapped_column(String(50), nullable=False)
    description: Mapped[str] = mapped_column(String(200), nullable=False)
    # Monto en COP como entero (positivo para ingresos, negativo para egresos)
    amount: Mapped[int] = mapped_column(BigInteger, nullable=False)
    # Balance acumulado después de este movimiento
    running_balance: Mapped[int] = mapped_column(BigInteger, nullable=False)
    # Estado
    is_projected: Mapped[bool] = mapped_column(default=True, nullable=False)
    is_confirmed: Mapped[bool] = mapped_column(default=False, nullable=False)
    confirmed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    # Referencia a entidad origen
    source_type: Mapped[Optional[str]] = mapped_column(
        String(30), nullable=True
    )  # income, expense, debt, investment, bill, payslip
    source_id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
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
        Index("ix_cash_flows_user_date", "user_id", "projection_date"),
        Index("ix_cash_flows_user_type", "user_id", "flow_type"),
        Index("ix_cash_flows_source", "source_type", "source_id"),
        CheckConstraint(
            "(flow_type IN ('income', 'investment') AND amount > 0) OR "
            "(flow_type IN ('expense', 'debt_payment', 'bill', 'transfer') AND amount < 0)",
            name="ck_cash_flows_amount_sign"
        ),
    )
