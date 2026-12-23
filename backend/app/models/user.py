"""User model - Usuarios del sistema."""

from datetime import datetime
from typing import Optional

from sqlalchemy import (
    BigInteger,
    DateTime,
    Index,
    Integer,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class User(Base):
    """Modelo de usuario con autenticación segura (Argon2id)."""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    # Email hasheado para privacidad (no almacenar email en texto plano)
    email_hash: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    # Contraseña hasheada con Argon2id
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    # 2FA TOTP
    totp_secret: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    is_2fa_enabled: Mapped[bool] = mapped_column(default=False, nullable=False)
    # Seguridad: intentos fallidos y bloqueo
    failed_login_attempts: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    locked_until: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    last_login_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    # Perfil
    full_name: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    timezone: Mapped[str] = mapped_column(String(50), default="America/Bogota", nullable=False)
    locale: Mapped[str] = mapped_column(String(10), default="es_CO", nullable=False)
    # Estado
    is_active: Mapped[bool] = mapped_column(default=True, nullable=False)
    is_verified: Mapped[bool] = mapped_column(default=False, nullable=False)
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
        Index("ix_users_email_hash", "email_hash"),
    )
