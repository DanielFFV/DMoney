"""
FastAPI application factory.
"""

import importlib

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.core.config import settings
from app.core.exceptions import DomainError


def create_app() -> FastAPI:
    app = FastAPI(
        title="FinControl API",
        description="Plataforma de finanzas personales",
        version="0.1.0",
        docs_url="/docs" if settings.app_debug else None,
        redoc_url="/redoc" if settings.app_debug else None,
    )

    # CORS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[settings.frontend_url],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Exception handlers
    @app.exception_handler(DomainError)
    async def domain_error_handler(request, exc: DomainError):
        return JSONResponse(
            status_code=400,
            content={"error": "domain_error", "message": str(exc)},
        )

    # Include routers
    from app.api.auth import router as auth_router
    from app.api.avalanche import router as avalanche_router
    from app.api.bills import router as bills_router
    from app.api.budgets import router as budgets_router
    from app.api.cash_flow import router as cash_flow_router
    from app.api.debts import router as debts_router
    from app.api.expenses import router as expenses_router
    from app.api.health import router as health_router
    import_router = importlib.import_module("app.api.import").router
    from app.api.incomes import router as incomes_router
    from app.api.investments import router as investments_router
    from app.api.month_close import router as month_close_router
    from app.api.payslips import router as payslips_router
    from app.api.review_queue import router as review_queue_router
    from app.api.v1.endpoints import transactions, users

    # Auth (Task 2.4)
    app.include_router(auth_router, prefix="/api/v1/auth", tags=["auth"])
    # Excel import (Task 2.5)
    app.include_router(import_router, prefix="/api/v1/import", tags=["import"])
    # Domain aggregates (Task 2.3)
    app.include_router(incomes_router, prefix="/api/v1/incomes", tags=["incomes"])
    app.include_router(
        expenses_router, prefix="/api/v1/expenses", tags=["expenses"]
    )
    app.include_router(debts_router, prefix="/api/v1/debts", tags=["debts"])
    app.include_router(
        investments_router, prefix="/api/v1/investments", tags=["investments"]
    )
    app.include_router(budgets_router, prefix="/api/v1/budgets", tags=["budgets"])
    app.include_router(payslips_router, prefix="/api/v1/payslips", tags=["payslips"])
    app.include_router(bills_router, prefix="/api/v1/bills", tags=["bills"])
    app.include_router(
        cash_flow_router, prefix="/api/v1/cash_flow", tags=["cash_flow"]
    )
    app.include_router(
        month_close_router, prefix="/api/v1/month_close", tags=["month_close"]
    )
    app.include_router(
        review_queue_router, prefix="/api/v1/review_queue", tags=["review_queue"]
    )
    app.include_router(avalanche_router, prefix="/api/v1/avalanche", tags=["avalanche"])
    # Health (root path, no version prefix)
    app.include_router(health_router)
    # Legacy endpoints (users, transactions)
    app.include_router(users.router, prefix="/api/v1/users", tags=["users"])
    app.include_router(
        transactions.router, prefix="/api/v1/transactions", tags=["transactions"]
    )

    return app


app = create_app()
