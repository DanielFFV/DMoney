"""
FastAPI application factory.
"""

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
    
    # Health check
    @app.get("/health", tags=["health"])
    async def health_check():
        return {"status": "ok", "version": "0.1.0"}
    
    # Include routers
    from app.api.auth import router as auth_router
    from app.api.v1.endpoints import transactions, users

    app.include_router(auth_router, prefix="/api/v1/auth", tags=["auth"])
    app.include_router(users.router, prefix="/api/v1/users", tags=["users"])
    app.include_router(transactions.router, prefix="/api/v1/transactions", tags=["transactions"])
    
    return app


app = create_app()