"""
Auth service - capa de servicios de autenticación.

Orquesta seguridad (Argon2id, JWT, TOTP) con persistencia (usuarios,
refresh tokens con rotación, secreto TOTP).
"""

from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.security import (
    create_token_pair,
    generate_totp_secret,
    hash_password,
    verify_password,
    verify_token,
    verify_totp_code,
)
from app.infrastructure.database.models import RefreshTokenModel, UserModel


class AuthService:
    """Servicio de autenticación: registro, login, refresh, logout, TOTP."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    # ------------------------------------------------------------------
    # Registro y autenticación
    # ------------------------------------------------------------------

    async def register(self, email: str, password: str) -> UserModel:
        """Registra un nuevo usuario.

        Raises:
            ValueError: si el email ya existe.
        """
        stmt = select(UserModel).where(UserModel.email == email)
        result = await self.session.execute(stmt)
        if result.scalar_one_or_none() is not None:
            raise ValueError("Email ya registrado")

        user = UserModel(
            email=email,
            hashed_password=hash_password(password),
        )
        self.session.add(user)
        await self.session.commit()
        await self.session.refresh(user)
        return user

    async def authenticate(self, email: str, password: str) -> UserModel | None:
        """Verifica credenciales. Devuelve el usuario o None."""
        stmt = select(UserModel).where(UserModel.email == email, UserModel.is_active)
        result = await self.session.execute(stmt)
        user = result.scalar_one_or_none()
        if user is None or not verify_password(password, user.hashed_password):
            return None
        return user

    # ------------------------------------------------------------------
    # Tokens (access + refresh con rotación)
    # ------------------------------------------------------------------

    async def create_tokens(self, user_id: int) -> tuple[str, str]:
        """Crea par de tokens y persiste el hash del refresh token."""
        access_token, refresh_token = create_token_pair(user_id)

        refresh_hash = hash_password(refresh_token)
        refresh_model = RefreshTokenModel(
            user_id=user_id,
            token_hash=refresh_hash,
            expires_at=datetime.now(UTC)
            + timedelta(days=settings.jwt_refresh_token_expire_days),
        )
        self.session.add(refresh_model)
        await self.session.commit()

        return access_token, refresh_token

    async def refresh_tokens(self, refresh_token: str) -> tuple[str, str] | None:
        """Rota un refresh token: revoca el usado y devuelve un par nuevo.

        Devuelve None si el refresh token es inválido, revocado o expirado.
        """
        payload = verify_token(refresh_token)
        if payload is None or payload.token_type != "refresh":  # noqa: S105
            return None

        user_id = payload.user_id

        # Buscar el token almacenado que coincida (no revocado, no expirado)
        stmt = select(RefreshTokenModel).where(RefreshTokenModel.user_id == user_id)
        result = await self.session.execute(stmt)
        tokens = result.scalars().all()

        now = datetime.now(UTC)
        valid_token = None
        for token in tokens:
            if verify_password(refresh_token, token.token_hash):
                expires_at = token.expires_at
                if expires_at.tzinfo is None:
                    expires_at = expires_at.replace(tzinfo=UTC)
                if token.revoked_at is None and expires_at > now:
                    valid_token = token
                    break

        if valid_token is None:
            return None

        # Revocar el token usado (rotación)
        valid_token.revoked_at = now

        # Crear nuevo par y persistir
        access_token, new_refresh_token = create_token_pair(user_id)
        new_refresh_hash = hash_password(new_refresh_token)
        new_refresh_model = RefreshTokenModel(
            user_id=user_id,
            token_hash=new_refresh_hash,
            expires_at=now + timedelta(days=settings.jwt_refresh_token_expire_days),
        )
        self.session.add(new_refresh_model)
        await self.session.commit()

        return access_token, new_refresh_token

    async def revoke_refresh_token(self, refresh_token: str) -> None:
        """Revoca un refresh token (logout). No falla si no existe."""
        try:
            payload = verify_token(refresh_token)
        except Exception:
            return
        if payload is None:
            return

        user_id = payload.user_id
        stmt = select(RefreshTokenModel).where(RefreshTokenModel.user_id == user_id)
        result = await self.session.execute(stmt)
        tokens = result.scalars().all()

        for token in tokens:
            if verify_password(refresh_token, token.token_hash):
                token.revoked_at = datetime.now(UTC)
                await self.session.commit()
                break

    # ------------------------------------------------------------------
    # TOTP (opcional)
    # ------------------------------------------------------------------

    async def enable_totp(self, user_id: int) -> str:
        """Genera y guarda el secreto TOTP del usuario (sin habilitar 2FA aún).

        Devuelve el secreto (para mostrar el QR). El 2FA solo se habilita
        tras confirmar un código válido con :meth:`confirm_totp`.
        """
        stmt = select(UserModel).where(UserModel.id == user_id)
        result = await self.session.execute(stmt)
        user = result.scalar_one_or_none()
        if user is None:
            raise ValueError("Usuario no encontrado")

        secret = generate_totp_secret()
        user.totp_secret = secret
        await self.session.commit()
        return secret

    async def confirm_totp(self, user_id: int, code: str) -> bool:
        """Verifica un código TOTP y, si es válido, habilita el 2FA del usuario.

        Returns True si el código fue válido y el 2FA se habilitó; False en caso contrario.
        """
        stmt = select(UserModel).where(UserModel.id == user_id)
        result = await self.session.execute(stmt)
        user = result.scalar_one_or_none()
        if user is None or not user.totp_secret:
            return False

        if not verify_totp_code(user.totp_secret, code):
            return False

        user.is_2fa_enabled = True
        await self.session.commit()
        return True

    async def verify_totp(self, user_id: int, code: str) -> bool:
        """Verifica un código TOTP contra el secreto guardado del usuario."""
        stmt = select(UserModel.totp_secret).where(UserModel.id == user_id)
        result = await self.session.execute(stmt)
        row = result.first()
        if row is None or not row[0]:
            return False
        return verify_totp_code(row[0], code)
