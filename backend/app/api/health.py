"""
Router de salud (Task 2.3).

Endpoint montado en la raíz: GET /health.
"""

from fastapi import APIRouter

router = APIRouter()


@router.get("/health", tags=["health"])
async def health_check():
    """Comprobación de estado de la API."""
    return {"status": "ok", "version": "0.1.0"}
