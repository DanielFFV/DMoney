"""
Endpoints de autenticación (Task 2.4).

Router montado bajo /api/v1/auth en app.api.main.
"""

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.database.session import get_session
from app.services.auth_service import AuthService

router = APIRouter()


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"  # noqa: S105


class RefreshRequest(BaseModel):
    refresh_token: str


@router.post("/login", response_model=TokenResponse)
async def login(
    data: LoginRequest,
    session: AsyncSession = Depends(get_session),  # noqa: B008
) -> TokenResponse:
    """Autentica usuario y devuelve par access + refresh token."""
    service = AuthService(session)
    user = await service.authenticate(data.email, data.password)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Credenciales inválidas",
        )

    access_token, refresh_token = await service.create_tokens(user.id)
    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
    )


@router.post("/refresh", response_model=TokenResponse)
async def refresh(
    data: RefreshRequest,
    session: AsyncSession = Depends(get_session),  # noqa: B008
) -> TokenResponse:
    """Rota el refresh token: devuelve un par nuevo y revoca el usado."""
    service = AuthService(session)
    result = await service.refresh_tokens(data.refresh_token)
    if result is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token inválido o revocado",
        )

    access_token, new_refresh_token = result
    return TokenResponse(
        access_token=access_token,
        refresh_token=new_refresh_token,
    )


@router.post("/logout", status_code=status.HTTP_200_OK)
async def logout(
    data: RefreshRequest,
    session: AsyncSession = Depends(get_session),  # noqa: B008
) -> dict[str, str]:
    """Revoca el refresh token (logout)."""
    service = AuthService(session)
    await service.revoke_refresh_token(data.refresh_token)
    return {"message": "Logged out successfully"}
