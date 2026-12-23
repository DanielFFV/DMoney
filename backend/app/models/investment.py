"""Investment model - Inversiones y ahorros."""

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


class Investment(Base):
    """Modelo para inversiones (CDT, fondos, acciones, cripto, etc.)."""

    __tablename__ = "investments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    # Información básica
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    institution: Mapped[str] = mapped_column(String(100), nullable=False)
    investment_type: Mapped[str] = mapped_column(
        String(30), nullable=False, index=True
    )  # cdt, mutual_fund, etf, stock, crypto, savings_account, other
    # Montos en COP como enteros
    invested_amount: Mapped[int] = mapped_column(BigInteger, nullable=False)
    current_value: Mapped[int] = mapped_column(BigInteger, nullable=False)
    # Rendimiento
    ea_return: Mapped[Optional[Decimal]] = mapped_column(
        Numeric(10, 6), nullable=True
    )  # Rendimiento Efectivo Anual
    mv_return: Mapped[Optional[Decimal]] = mapped_column(
        Numeric(10, 6), nullable=True
    )
    # Fechas
    start_date: Mapped[Date] = mapped_column(Date, nullable=False)
    maturity_date: Mapped[Optional[Date]] = mapped_column(Date, nullable=True)
    last_valuation_date: Mapped[Optional[Date]] = mapped_column(Date, nullable=True)
    # Estado
    is_active: Mapped[bool] = mapped_column(default=True, nullable=False)
    is_liquid: Mapped[bool] = mapped_column(default=True, nullable=False)
    # Para cálculo de ganancias
    total_returns: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)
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
        Index("ix_investments_user_active", "user_id", "is_active"),
        Index("ix_investments_user_type", "user_id", "investment_type"),
        Index("ix_investments_maturity", "user_id", "maturity_date"),
    )
