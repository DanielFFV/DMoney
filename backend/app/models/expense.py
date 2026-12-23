"""Expense model - Gastos y egresos."""

from datetime import datetime
from decimal import Decimal
from typing import Optional

from sqlalchemy import (
    BigInteger,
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
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Expense(Base):
    """Modelo para gastos (compras, servicios, suscripciones, etc.)."""

    __tablename__ = "expenses"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    # Monto en COP como entero
    amount: Mapped[int] = mapped_column(BigInteger, nullable=False)
    exchange_rate: Mapped[Optional[Decimal]] = mapped_column(
        Numeric(10, 6), nullable=True
    )
    currency: Mapped[str] = mapped_column(String(3), default="COP", nullable=False)
    description: Mapped[str] = mapped_column(String(200), nullable=False)
    category: Mapped[str] = mapped_column(String(50), nullable=False, index=True)  # food, transport, health, entertainment, etc.
    subcategory: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    merchant: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    payment_method: Mapped[Optional[str]] = mapped_column(
        String(50), nullable=True
    )  # cash, debit, credit, transfer
    installments: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    current_installment: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    is_recurring: Mapped[bool] = mapped_column(default=False, nullable=False)
    frequency: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    spent_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, index=True
    )
    gmail_message_id: Mapped[Optional[str]] = mapped_column(
        String(255), nullable=True, index=True
    )
    content_hash: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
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
        Index("ix_expenses_user_spent", "user_id", "spent_at"),
        Index("ix_expenses_user_category", "user_id", "category"),
        Index("ix_expenses_user_subcategory", "user_id", "subcategory"),
        UniqueConstraint(
            "user_id", "gmail_message_id", name="uq_expenses_gmail_message"
        ),
    )