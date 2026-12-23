"""Annual Constants model - Constantes anuales (SMLMV, UVT, auxilio transporte, tarifas Davibank)."""

from datetime import datetime
from decimal import Decimal
from typing import Optional

from sqlalchemy import (
    BigInteger,
    DateTime,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class AnnualConstants(Base):
    """
    Tabla de constantes anuales con vigencia.
    
    Nunca hardcodear valores - siempre consultar esta tabla.
    Valores 2025 del spec; 2026+ de fuentes oficiales.
    """

    __tablename__ = "annual_constants"

    year: Mapped[int] = mapped_column(Integer, primary_key=True)
    # Constantes legales Colombia (en COP como enteros)
    smmlv: Mapped[int] = mapped_column(BigInteger, nullable=False)  # Salario Mínimo Mensual Legal Vigente
    aux_transporte: Mapped[int] = mapped_column(BigInteger, nullable=False)  # Auxilio de transporte
    uvt: Mapped[int] = mapped_column(BigInteger, nullable=False)  # Unidad de Valor Tributario
    # Tarifas Davibank (basadas en ≥3 extractos reales)
    davibank_fee: Mapped[int] = mapped_column(BigInteger, nullable=False)  # Cuota de manejo mensual
    davibank_insurance: Mapped[int] = mapped_column(BigInteger, nullable=False)  # Seguro de vida/protección
    davibank_mv_rate: Mapped[Decimal] = mapped_column(
        Numeric(10, 6), nullable=False
    )  # Tasa M.V. (Mensual Vencida) como decimal
    davibank_ea_rate: Mapped[Decimal] = mapped_column(
        Numeric(10, 6), nullable=False
    )  # Tasa E.A. (Efectiva Anual) como decimal
    # Vigencia
    valid_from: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    valid_to: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    # Fuente
    source_url: Mapped[str] = mapped_column(Text, nullable=False)
    source_description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    # Metadatos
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
        Index("ix_annual_constants_valid_from", "valid_from"),
        Index("ix_annual_constants_valid_to", "valid_to"),
    )
