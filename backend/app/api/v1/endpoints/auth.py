"""
Endpoints de autenticación.
"""

from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.security import create_token_pair, decode_token, hash_password, verify_password
from app.infrastructure.database.models import RefreshTokenModel, UserModel
from app.infrastructure.database.session import get_session

router = APIRouter()


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class RefreshRequest(BaseModel):
    refresh_token: str


@router.post("/login", response_model=TokenResponse)
async def login(
    data: LoginRequest,
    session: AsyncSession = Depends(get_session),
):
    stmt = select(UserModel).where(UserModel.email == data.email, UserModel.is_active)
    result = await session.execute(stmt)
    user = result.scalar_one_or_none()
    
    if not user or not verify_password(data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Credenciales inválidas",
        )
    
    access_token, refresh_token = create_token_pair(user.id)
    
    # Guardar hash del refresh token
    refresh_hash = hash_password(refresh_token)  # Reutilizar hasher para token
    refresh_model = RefreshTokenModel(
        user_id=user.id,
        token_hash=refresh_hash,
        expires_at=datetime.now(UTC) + timedelta(days=settings.jwt_refresh_token_expire_days),
    )
    session.add(refresh_model)
    await session.commit()
    
    return TokenResponse(access_token=access_token, refresh_token=refresh_token)


@router.post("/refresh", response_model=TokenResponse)
async def refresh(
    data: RefreshRequest,
    session: AsyncSession = Depends(get_session),
):
    try:
        payload = decode_token(data.refresh_token)
        if payload.get("type") != "refresh":
            raise HTTPException(status_code=401, detail="Token inválido")
        user_id = int(payload.get("sub"))
    except Exception:
        raise HTTPException(status_code=401, detail="Token inválido")
    
    # Verificar refresh token en DB (no revocado, no expirado)
    stmt = select(RefreshTokenModel).where(RefreshTokenModel.user_id == user_id)
    result = await session.execute(stmt)
    tokens = result.scalars().all()
    
    valid_token = None
    now = datetime.now(UTC)
    for token in tokens:
        if verify_password(data.refresh_token, token.token_hash):
            # SQLite stores timezone-aware datetimes as naive UTC
            expires_at = token.expires_at
            if expires_at.tzinfo is None:
                expires_at = expires_at.replace(tzinfo=UTC)
            if token.revoked_at is None and expires_at > now:
                valid_token = token
                break
    
    if not valid_token:
        raise HTTPException(status_code=401, detail="Refresh token inválido o revocado")
    
    # Revocar token usado (rotación)
    valid_token.revoked_at = datetime.now(UTC)
    
    # Crear nuevo par
    access_token, new_refresh_token = create_token_pair(user_id)
    
    new_refresh_hash = hash_password(new_refresh_token)
    new_refresh_model = RefreshTokenModel(
        user_id=user_id,
        token_hash=new_refresh_hash,
        expires_at=datetime.now(UTC) + timedelta(days=settings.jwt_refresh_token_expire_days),
    )
    session.add(new_refresh_model)
    await session.commit()
    
    return TokenResponse(access_token=access_token, refresh_token=new_refresh_token)


@router.post("/logout")
async def logout(
    data: RefreshRequest,
    session: AsyncSession = Depends(get_session),
):
    """Revoca refresh token (logout)."""
    try:
        payload = decode_token(data.refresh_token)
        user_id = int(payload.get("sub"))
    except Exception:
        raise HTTPException(status_code=401, detail="Token inválido")
    
    stmt = select(RefreshTokenModel).where(RefreshTokenModel.user_id == user_id)
    result = await session.execute(stmt)
    tokens = result.scalars().all()
    
    for token in tokens:
        if verify_password(data.refresh_token, token.token_hash):
            token.revoked_at = datetime.now(UTC)
            await session.commit()
            break
    
    return {"message": "Logged out successfully"}