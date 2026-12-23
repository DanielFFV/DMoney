"""Budget model - Presupuestos mensuales por categoría."""

from datetime import date, datetime
from typing import Optional

from sqlalchemy import (
    BigInteger,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class Budget(Base):
    """Modelo para presupuesto mensual por categoría."""

    __tablename__ = "budgets"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    # Período del presupuesto (primer día del mes)
    period_start: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    period_end: Mapped[date] = mapped_column(Date, nullable=False)
    # Categoría y monto
    category: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    subcategory: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    # Monto en COP como entero
    allocated_amount: Mapped[int] = mapped_column(BigInteger, nullable=False)
    spent_amount: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)
    # Alertas
    alert_threshold_pct: Mapped[int] = mapped_column(Integer, default=80, nullable=False)
    alert_triggered: Mapped[bool] = mapped_column(default=False, nullable=False)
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
            "user_id", "period_start", "category", "subcategory",
            name="uq_budget_user_period_category"
        ),
        Index("ix_budgets_user_period", "user_id", "period_start"),
    )
