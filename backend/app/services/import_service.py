"""
Servicio de importación de Excel (Task 2.5).

Lee archivos de Excel (DMoney_Abril_2026.xlsx y similares), mapea las
columnas a registros de ingreso/gasto y los persiste de forma idempotente.
"""

from __future__ import annotations

import hashlib
import re
import unicodedata
from datetime import date, datetime
from pathlib import Path
from typing import TypedDict, cast

import pandas as pd  # type: ignore[import-untyped]

from app.repositories.protocols import ExpenseRepository, IncomeRepository

# Columnas reconocidas (tras normalización) y el campo al que se mapean.
_COLUMN_MAP = {
    "fecha": "date",
    "categoria": "category",
    "categoría": "category",
    "monto": "amount",
    "monto cop": "amount",
    "descripcion": "description",
    "descripción": "description",
    "tipo": "tipo",
}

# Valores de tipo que se consideran ingreso / gasto.
_TIPO_INGRESO = {"ingreso", "ingresos", "income", "ing"}
_TIPO_GASTO = {"gasto", "gastos", "expense", "exp", "egreso"}


class _ImportRow(TypedDict):
    date: date
    category: str
    amount: int
    description: str
    tipo: str


def _normalize(text: object) -> str:
    """Devuelve una versión minúscula sin tildes ni signos de puntuación."""
    text = str(text).strip().lower()
    text = unicodedata.normalize("NFKD", text)
    text = "".join(c for c in text if not unicodedata.combining(c))
    text = re.sub(r"[^a-z0-9]+", " ", text)
    return text.strip()


def _detect_tipo(sheet_name: str, columns: list[str]) -> str | None:
    """Infere si una hoja representa ingresos o gastos.

    Prioridad: columna "tipo" si existe; de lo contrario, el nombre de la hoja.
    Devuelve None si la hoja no debe importarse.
    """
    normalized_cols = [_normalize(c) for c in columns]
    if "tipo" in normalized_cols:
        return None  # el tipo se lee fila a fila
    name = _normalize(sheet_name)
    if "ingres" in name:
        return "ingreso"
    if "gast" in name or "egres" in name:
        return "gasto"
    return None


def _tipo_from_value(value: object) -> str | None:
    """Clasifica el valor de una celda 'tipo' como ingreso/gasto."""
    if value is None or (isinstance(value, float) and value != value):  # NaN
        return None
    key = _normalize(value)
    if key in _TIPO_INGRESO:
        return "ingreso"
    if key in _TIPO_GASTO:
        return "gasto"
    return None


def _map_columns(columns: list[str]) -> dict[str, int]:
    """Mapea nombre de columna normalizado -> índice de columna."""
    mapping: dict[str, int] = {}
    for idx, col in enumerate(columns):
        norm = _normalize(col)
        for key, field in _COLUMN_MAP.items():
            if key in norm and field not in mapping:
                mapping[field] = idx
    return mapping


def _parse_date(value: object) -> date | None:
    """Convierte un valor de celda en date."""
    if value is None or (isinstance(value, float) and value != value):
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    try:
        parsed = pd.to_datetime(value, errors="raise")
        result: date = parsed.date()
        return result
    except Exception:
        return None


def _parse_amount(value: object) -> int | None:
    """Convierte un monto en entero COP. Devuelve None si no es válido."""
    if value is None or (isinstance(value, float) and value != value):
        return None
    try:
        return round(cast(float, value))
    except (TypeError, ValueError):
        return None


def _valid_date(raw: object) -> bool:
    """True si el valor de celda es una fecha parseable."""
    return _parse_date(raw) is not None


def _required_category(raw: object) -> bool:
    """True si la categoría está presente, no vacía y no es 'TOTAL'."""
    if raw is None or (isinstance(raw, float) and raw != raw):
        return False
    text = str(raw).strip()
    return bool(text) and text.upper() != "TOTAL"


def _positive_amount(raw: object) -> bool:
    """True si el monto es un entero positivo."""
    amount = _parse_amount(raw)
    return amount is not None and amount > 0


def _clean_description(raw: object) -> str:
    """Devuelve la descripción limpia, o cadena vacía si falta/NaN."""
    if raw is None or (isinstance(raw, float) and raw != raw):
        return ""
    return str(raw).strip()


def _resolve_tipo(cell_tipo: object, tipo_hoja: str | None) -> str | None:
    """Resuelve el tipo de movimiento desde la celda o el tipo de hoja."""
    tipo = _tipo_from_value(cell_tipo)
    if tipo is None:
        tipo = tipo_hoja
    return tipo if tipo in ("ingreso", "gasto") else None


def _content_hash(user_id: int, tipo: str, row: _ImportRow) -> str:
    """Hash determinista para detectar duplicados dentro de una importación."""
    payload = "|".join(str(row[k]) for k in ("date", "category", "amount", "description"))
    return hashlib.sha256(f"{user_id}:{tipo}:{payload}".encode()).hexdigest()


class ImportService:
    """Servicio para importar registros desde un archivo Excel."""

    def __init__(
        self, income_repo: IncomeRepository, expense_repo: ExpenseRepository
    ) -> None:
        self._income_repo = income_repo
        self._expense_repo = expense_repo

    async def import_excel(self, user_id: int, file_path: str) -> dict[str, int]:
        """Importa ingresos y gastos desde un archivo Excel.

        Returns:
            Diccionario con claves incomes, expenses, skipped y
            records_imported.
        """
        path = Path(file_path)
        if not path.exists():
            raise FileNotFoundError(f"Archivo no encontrado: {file_path}")

        xl = pd.ExcelFile(path)
        try:
            summary = {"incomes": 0, "expenses": 0, "skipped": 0, "records_imported": 0}
            seen_hashes: set[str] = set()

            for sheet_name in xl.sheet_names:
                await self._process_sheet(
                    sheet_name, xl, user_id, seen_hashes, summary
                )

            summary["records_imported"] = summary["incomes"] + summary["expenses"]
            return summary
        finally:
            xl.close()

    async def _process_sheet(
        self,
        sheet_name: str,
        xl: pd.ExcelFile,
        user_id: int,
        seen_hashes: set[str],
        summary: dict[str, int],
    ) -> None:
        """Procesa una hoja del libro de Excel."""
        df = pd.read_excel(xl, sheet_name=sheet_name)
        if df.empty:
            return
        columns = list(df.columns)
        col_map = _map_columns(columns)
        if "date" not in col_map or "category" not in col_map or "amount" not in col_map:
            return
        tipo_hoja = _detect_tipo(sheet_name, columns)

        for _, row in df.iterrows():
            await self._process_row(
                row, col_map, tipo_hoja, user_id, seen_hashes, summary
            )

    async def _process_row(
        self,
        row: pd.Series,
        col_map: dict[str, int],
        tipo_hoja: str | None,
        user_id: int,
        seen_hashes: set[str],
        summary: dict[str, int],
    ) -> None:
        """Procesa una sola fila: la mapea, valida, deduplica y persiste."""
        mapped = self._map_row(row, col_map, tipo_hoja)
        if mapped is None:
            summary["skipped"] += 1
            return

        chash = _content_hash(user_id, mapped["tipo"], mapped)
        if chash in seen_hashes:
            summary["skipped"] += 1
            return
        seen_hashes.add(chash)

        try:
            if mapped["tipo"] == "ingreso":
                await self._income_repo.add(
                    user_id=user_id,
                    category=mapped["category"],
                    amount=mapped["amount"],
                    description=mapped["description"],
                    date=mapped["date"],
                    source="Excel import",
                )
                summary["incomes"] += 1
            else:
                await self._expense_repo.add(
                    user_id=user_id,
                    category=mapped["category"],
                    amount=mapped["amount"],
                    description=mapped["description"],
                    date=mapped["date"],
                    notes="Excel import",
                )
                summary["expenses"] += 1
        except ValueError:
            summary["skipped"] += 1

    def _map_row(
        self,
        row: pd.Series,
        col_map: dict[str, int],
        tipo_hoja: str | None,
    ) -> _ImportRow | None:
        """Mapea una fila del DataFrame a un diccionario de campos.

        Devuelve None si la fila debe saltarse (faltan campos obligatorios).
        """

        def cell(field: str) -> object:
            idx = col_map.get(field)
            if idx is None:
                return None
            return row.iloc[idx]

        date_raw = cell("date")
        category_raw = cell("category")
        amount_raw = cell("amount")
        description_raw = cell("description")
        tipo_raw = cell("tipo")

        if not _valid_date(date_raw):
            return None
        if not _required_category(category_raw):
            return None
        category = str(category_raw).strip()
        if not _positive_amount(amount_raw):
            return None
        amount = _parse_amount(amount_raw)
        description = _clean_description(description_raw)

        tipo = _resolve_tipo(tipo_raw, tipo_hoja)
        if tipo is None:
            return None

        return _ImportRow(
            date=_parse_date(date_raw),
            category=category,
            amount=amount,
            description=description,
            tipo=tipo,
        )
