"""
Tests de integración para la API de importación de Excel (Task 2.5).
"""
import pandas as pd
import pytest
from httpx import AsyncClient


def _write_xlsx(path, incomes, expenses):
    """Escribe un archivo xlsx con hojas Ingresos y Gastos."""
    with pd.ExcelWriter(path) as writer:
        if incomes:
            pd.DataFrame(incomes).to_excel(writer, sheet_name="Ingresos", index=False)
        if expenses:
            pd.DataFrame(expenses).to_excel(writer, sheet_name="Gastos", index=False)


@pytest.mark.asyncio
async def test_import_excel(client: AsyncClient, auth_headers, tmp_path):
    """Importar un xlsx devuelve 200 y registra al menos un registro."""
    file_path = tmp_path / "import.xlsx"
    _write_xlsx(
        file_path,
        incomes=[
            {
                "Fecha": "2026-04-10",
                "Categoría": "Sueldo",
                "Monto (COP)": 3000000,
                "Descripción": "Sueldo neto abril",
            },
            {
                "Fecha": "2026-04-15",
                "Categoría": "Freelance",
                "Monto (COP)": 1200000,
                "Descripción": "Proyecto web",
            },
        ],
        expenses=[
            {
                "Fecha": "2026-04-05",
                "Categoría": "Gym",
                "Monto (COP)": 100000,
                "Descripción": "Subscripción mensual",
            },
            {
                "Fecha": "2026-04-12",
                "Categoría": "Teléfono",
                "Monto (COP)": 150000,
                "Descripción": "Celular/internet",
            },
        ],
    )

    with open(file_path, "rb") as f:
        response = await client.post(
            "/api/v1/import/",
            files={
                "file": (
                    "import.xlsx",
                    f,
                    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                )
            },
            headers=auth_headers,
        )

    assert response.status_code == 200
    data = response.json()
    assert data["records_imported"] > 0
    assert data["incomes"] == 2
    assert data["expenses"] == 2


@pytest.mark.asyncio
async def test_import_excel_skips_duplicate_rows(client: AsyncClient, auth_headers, tmp_path):
    """Filas duplicadas dentro del mismo archivo se importan una sola vez."""
    file_path = tmp_path / "import.xlsx"
    _write_xlsx(
        file_path,
        incomes=[
            {
                "Fecha": "2026-04-10",
                "Categoría": "Sueldo",
                "Monto (COP)": 3000000,
                "Descripción": "Sueldo neto abril",
            },
            {
                "Fecha": "2026-04-10",
                "Categoría": "Sueldo",
                "Monto (COP)": 3000000,
                "Descripción": "Sueldo neto abril",
            },
        ],
        expenses=[],
    )

    with open(file_path, "rb") as f:
        response = await client.post(
            "/api/v1/import/",
            files={
                "file": (
                    "import.xlsx",
                    f,
                    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                )
            },
            headers=auth_headers,
        )

    assert response.status_code == 200
    data = response.json()
    assert data["records_imported"] == 1
    assert data["incomes"] == 1
    assert data["skipped"] == 1


@pytest.mark.asyncio
async def test_import_excel_missing_auth(client: AsyncClient, tmp_path):
    """Sin token de autenticación devuelve 401."""
    file_path = tmp_path / "import.xlsx"
    _write_xlsx(
        file_path,
        incomes=[
            {
                "Fecha": "2026-04-10",
                "Categoría": "Sueldo",
                "Monto (COP)": 3000000,
                "Descripción": "Sueldo neto abril",
            },
        ],
        expenses=[],
    )

    with open(file_path, "rb") as f:
        response = await client.post(
            "/api/v1/import/",
            files={
                "file": (
                    "import.xlsx",
                    f,
                    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                )
            },
        )

    assert response.status_code == 401


@pytest.mark.asyncio
async def test_import_excel_bad_amounts_are_skipped(client: AsyncClient, auth_headers, tmp_path):
    """Montos nulos, cero o negativos se saltan y no se importan."""
    file_path = tmp_path / "import.xlsx"
    _write_xlsx(
        file_path,
        incomes=[
            {
                "Fecha": "2026-04-10",
                "Categoría": "Sueldo",
                "Monto (COP)": 0,
                "Descripción": "monto cero",
            },
            {
                "Fecha": "2026-04-11",
                "Categoría": "Sueldo",
                "Monto (COP)": -5000,
                "Descripción": "monto negativo",
            },
            {
                "Fecha": "2026-04-12",
                "Categoría": "Sueldo",
                "Monto (COP)": 3000000,
                "Descripción": "monto valido",
            },
        ],
        expenses=[],
    )

    with open(file_path, "rb") as f:
        response = await client.post(
            "/api/v1/import/",
            files={
                "file": (
                    "import.xlsx",
                    f,
                    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                )
            },
            headers=auth_headers,
        )

    assert response.status_code == 200
    data = response.json()
    assert data["records_imported"] == 1
    assert data["incomes"] == 1
    assert data["skipped"] == 2


@pytest.mark.asyncio
async def test_import_excel_unknown_sheet_is_skipped(client: AsyncClient, auth_headers, tmp_path):
    """Hoja con nombre desconocido (Presupuesto) no importa registros."""
    file_path = tmp_path / "import.xlsx"
    with pd.ExcelWriter(file_path) as writer:
        pd.DataFrame(
            [
                {
                    "Fecha": "2026-04-10",
                    "Categoría": "Sueldo",
                    "Monto (COP)": 3000000,
                    "Descripción": "Sueldo",
                }
            ]
        ).to_excel(writer, sheet_name="Presupuesto", index=False)

    with open(file_path, "rb") as f:
        response = await client.post(
            "/api/v1/import/",
            files={
                "file": (
                    "import.xlsx",
                    f,
                    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                )
            },
            headers=auth_headers,
        )

    assert response.status_code == 200
    data = response.json()
    assert data["records_imported"] == 0


@pytest.mark.asyncio
async def test_import_excel_missing_required_columns(client: AsyncClient, auth_headers, tmp_path):
    """Hoja que falta una columna obligatoria (Monto) no importa registros."""
    file_path = tmp_path / "import.xlsx"
    with pd.ExcelWriter(file_path) as writer:
        pd.DataFrame(
            [
                {
                    "Fecha": "2026-04-10",
                    "Categoría": "Sueldo",
                    "Descripción": "Sueldo",
                }
            ]
        ).to_excel(writer, sheet_name="Ingresos", index=False)

    with open(file_path, "rb") as f:
        response = await client.post(
            "/api/v1/import/",
            files={
                "file": (
                    "import.xlsx",
                    f,
                    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                )
            },
            headers=auth_headers,
        )

    assert response.status_code == 200
    data = response.json()
    assert data["records_imported"] == 0
