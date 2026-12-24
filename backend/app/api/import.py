"""
Router de importación de Excel (Task 2.5).

Endpoint montado bajo /api/v1/import en app.api.main.
Router fino: valida la entrada, delega en ImportService.
"""

from __future__ import annotations

import logging
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Annotated

from fastapi import APIRouter, File, HTTPException, UploadFile, status
from pydantic import BaseModel

from app.api.dependencies import (
    CurrentUser,
    ExpenseRepoDep,
    IncomeRepoDep,
)
from app.services.import_service import ImportService

router = APIRouter()

logger = logging.getLogger(__name__)


class ImportSummary(BaseModel):
    """Resumen del resultado de una importación de Excel."""

    incomes: int
    expenses: int
    skipped: int
    records_imported: int


@router.post(
    "",
    response_model=ImportSummary,
    status_code=status.HTTP_200_OK,
    summary="Importar ingresos y gastos desde un archivo Excel",
)
async def import_excel(
    file: Annotated[UploadFile, File(description="Archivo .xlsx con hojas Ingresos/Gastos")],
    current_user: CurrentUser,
    income_repo: IncomeRepoDep,
    expense_repo: ExpenseRepoDep,
) -> ImportSummary:
    """Importa registros desde un archivo Excel de forma idempotente."""
    service = ImportService(income_repo, expense_repo)

    suffix = Path(file.filename or "import").suffix or ".xlsx"
    with NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
        tmp.write(await file.read())
        tmp.flush()
        tmp_path = tmp.name
    try:
        try:
            summary = await service.import_excel(current_user.id, tmp_path)
        finally:
            Path(tmp_path).unlink(missing_ok=True)
    except Exception as exc:
        logger.exception("No se pudo procesar el archivo Excel: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No se pudo procesar el archivo Excel",
        ) from exc

    return ImportSummary(**summary)
