"""Debt model - Deudas y obligaciones financieras."""

from datetime import datetime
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
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class Debt(Base):
    """Modelo para deudas (tarjetas, préstamos, hipotecas, etc.)."""

    __tablename__ = "debts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    # Información básica
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    institution: Mapped[str] = mapped_column(String(100), nullable=False)
    debt_type: Mapped[str] = mapped_column(
        String(30), nullable=False
    )  # credit_card, personal_loan, mortgage, vehicle, student, other
    # Montos en COP como enteros
    original_amount: Mapped[int] = mapped_column(BigInteger, nullable=False)
    current_balance: Mapped[int] = mapped_column(BigInteger, nullable=False, index=True)
    # Tasas como Numeric(10,6) - EA (Efectiva Anual), MV (Mensual Vencida), diaria
    ea_rate: Mapped[Decimal] = mapped_column(Numeric(10, 6), nullable=False)  # Tasa Efectiva Anual
    mv_rate: Mapped[Decimal] = mapped_column(Numeric(10, 6), nullable=False)  # Tasa Mensual Vencida
    daily_rate: Mapped[Decimal] = mapped_column(Numeric(10, 6), nullable=False)  # Tasa diaria
    # Cuota de manejo y seguro (para tarjetas Davibank)
    monthly_fee: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    insurance_fee: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    # Fechas
    start_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    due_date: Mapped[Date] = mapped_column(Date, nullable=False, index=True)  # Día de pago mensual
    next_payment_date: Mapped[Date] = mapped_column(Date, nullable=False, index=True)
    end_date: Mapped[Optional[Date]] = mapped_column(Date, nullable=True)
    # Cuotas
    total_installments: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    paid_installments: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    installment_amount: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    # Pago mínimo
    minimum_payment: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    minimum_payment_pct: Mapped[Optional[Decimal]] = mapped_column(
        Numeric(10, 6), nullable=True
    )  # Porcentaje del saldo (consistente con otras tasas)
    # Estado
    is_active: Mapped[bool] = mapped_column(default=True, nullable=False)
    is_closed: Mapped[bool] = mapped_column(default=False, nullable=False)
    closed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    # Para estrategia avalancha
    avalanche_priority: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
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
        Index("ix_debts_user_active", "user_id", "is_active"),
        Index("ix_debts_user_type", "user_id", "debt_type"),
        Index("ix_debts_next_payment", "user_id", "next_payment_date"),
    )
