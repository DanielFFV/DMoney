"""
Dependencias de FastAPI: DB session, auth, pagination.
"""

from typing import Annotated

from fastapi import Depends, HTTPException, Query, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import decode_token
from app.infrastructure.database.models import UserModel
from app.infrastructure.database.session import get_session
from app.infrastructure.repositories.sql_transaction_repo import SqlTransactionRepository

# OAuth2 scheme
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")


async def get_current_user(
    token: Annotated[str, Depends(oauth2_scheme)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> UserModel:
    """Obtiene usuario actual desde token JWT."""
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="No se pudieron validar las credenciales",
        headers={"WWW-Authenticate": "Bearer"},
    )
    
    try:
        payload = decode_token(token)
        if payload.get("type") != "access":
            raise credentials_exception
        user_id: str = payload.get("sub")
        if user_id is None:
            raise credentials_exception
    except Exception:
        raise credentials_exception
    
    stmt = select(UserModel).where(UserModel.id == int(user_id), UserModel.is_active)
    result = await session.execute(stmt)
    user = result.scalar_one_or_none()
    
    if user is None:
        raise credentials_exception
    
    return user


CurrentUser = Annotated[UserModel, Depends(get_current_user)]


# Pagination
def pagination_params(
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> dict:
    return {"limit": limit, "offset": offset}


# Repository dependencies
async def get_transaction_repo(
    session: Annotated[AsyncSession, Depends(get_session)],
):
    from app.infrastructure.repositories.sql_transaction_repo import SqlTransactionRepository
    return SqlTransactionRepository(session)


TransactionRepoDep = Annotated[SqlTransactionRepository, Depends(get_transaction_repo)]