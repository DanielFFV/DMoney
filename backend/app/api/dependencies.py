"""
Dependencias de FastAPI: DB session, auth, pagination.
"""

from typing import Annotated

from fastapi import Depends, HTTPException, Query, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import decode_token
from app.domain.repositories.transaction_repo import TransactionRepository
from app.infrastructure.database.models import UserModel
from app.infrastructure.database.session import get_session
from app.repositories.protocols import (
    BillRepository,
    BudgetRepository,
    CashFlowRepository,
    DebtRepository,
    ExpenseRepository,
    IncomeRepository,
    InvestmentRepository,
    MonthCloseRepository,
    PayslipRepository,
)
from app.repositories.sql_bill_repo import SQLBillRepo
from app.repositories.sql_budget_repo import SQLBudgetRepo
from app.repositories.sql_cash_flow_repo import SQLCashFlowRepo
from app.repositories.sql_debt_repo import SQLDebtRepo
from app.repositories.sql_expense_repo import SQLExpenseRepo
from app.repositories.sql_income_repo import SQLIncomeRepo
from app.repositories.sql_investment_repo import SQLInvestmentRepo
from app.repositories.sql_month_close_repo import SQLMonthCloseRepo
from app.repositories.sql_payslip_repo import SQLPayslipRepo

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


TransactionRepoDep = Annotated[TransactionRepository, Depends(get_transaction_repo)]


# Repository dependencies (domain aggregates)
async def get_income_repo(
    session: Annotated[AsyncSession, Depends(get_session)],
) -> SQLIncomeRepo:
    return SQLIncomeRepo(session)


async def get_expense_repo(
    session: Annotated[AsyncSession, Depends(get_session)],
) -> SQLExpenseRepo:
    return SQLExpenseRepo(session)


async def get_debt_repo(
    session: Annotated[AsyncSession, Depends(get_session)],
) -> SQLDebtRepo:
    return SQLDebtRepo(session)


async def get_investment_repo(
    session: Annotated[AsyncSession, Depends(get_session)],
) -> SQLInvestmentRepo:
    return SQLInvestmentRepo(session)


async def get_budget_repo(
    session: Annotated[AsyncSession, Depends(get_session)],
) -> SQLBudgetRepo:
    return SQLBudgetRepo(session)


async def get_payslip_repo(
    session: Annotated[AsyncSession, Depends(get_session)],
) -> SQLPayslipRepo:
    return SQLPayslipRepo(session)


async def get_bill_repo(
    session: Annotated[AsyncSession, Depends(get_session)],
) -> SQLBillRepo:
    return SQLBillRepo(session)


async def get_cash_flow_repo(
    session: Annotated[AsyncSession, Depends(get_session)],
) -> SQLCashFlowRepo:
    return SQLCashFlowRepo(session)


async def get_month_close_repo(
    session: Annotated[AsyncSession, Depends(get_session)],
) -> SQLMonthCloseRepo:
    return SQLMonthCloseRepo(session)


IncomeRepoDep = Annotated[IncomeRepository, Depends(get_income_repo)]
ExpenseRepoDep = Annotated[ExpenseRepository, Depends(get_expense_repo)]
DebtRepoDep = Annotated[DebtRepository, Depends(get_debt_repo)]
InvestmentRepoDep = Annotated[InvestmentRepository, Depends(get_investment_repo)]
BudgetRepoDep = Annotated[BudgetRepository, Depends(get_budget_repo)]
PayslipRepoDep = Annotated[PayslipRepository, Depends(get_payslip_repo)]
BillRepoDep = Annotated[BillRepository, Depends(get_bill_repo)]
CashFlowRepoDep = Annotated[CashFlowRepository, Depends(get_cash_flow_repo)]
MonthCloseRepoDep = Annotated[MonthCloseRepository, Depends(get_month_close_repo)]