"""
Clasificador de comercios: reglas → correcciones de usuario → lista cerrada.

Prioridad de clasificación (de mayor a menor autoridad):
  1. Corrección previa del usuario (sobrescribe la regla).
  2. Mapa de reglas por palabra clave (comercio → categoría).
  3. Clasificador de lista cerrada (EXPENSE_CATEGORIES), fallback a "Otros".

Toda categoría devuelta pertenece a la lista cerrada ``EXPENSE_CATEGORIES``.
"""

from __future__ import annotations

from app.core.constants import EXPENSE_CATEGORIES
from app.domain.models.transaction import TransactionRaw

__all__ = [
    "EXPENSE_CATEGORIES",
    "MERCHANT_RULES",
    "ClassifierService",
    "classify_transaction",
    "record_user_correction",
]

_CATEGORY_DEFAULT = "Otros"

# Mapa de reglas: palabra clave del comercio (normalizada) → categoría.
# Todas las categorías deben pertenecer a EXPENSE_CATEGORIES.
MERCHANT_RULES: dict[str, str] = {
    "EXITO": "Alimentación",
    "CARULLA": "Alimentación",
    "JUMBO": "Alimentación",
    "OLYMPICA": "Alimentación",
    "D1": "Alimentación",
    "ARA": "Alimentación",
    "STARBUCKS": "Ocio",
    "DOMINOS": "Ocio",
    "UBER": "Transporte",
    "CABIFY": "Transporte",
    "TERPEL": "Transporte",
    "CLARO": "Servicios",
    "MOVISTAR": "Servicios",
    "ENEL": "Servicios",
    "CODINSA": "Servicios",
    "FARMACIA": "Salud",
    "CRUZVERDE": "Salud",
    "SODIMAC": "Vivienda",
    "HACEB": "Vivienda",
}


class ClassifierService:
    """Clasifica transacciones crudas en categorías de la lista cerrada."""

    def __init__(self, user_corrections: dict[tuple[int, str], str] | None = None) -> None:
        self._corrections: dict[tuple[int, str], str] = {}
        if user_corrections:
            for (user_id, comercio), category in user_corrections.items():
                self.record_correction(user_id, comercio, category)

    def classify_transaction(self, transaction: TransactionRaw, user_id: int) -> str:
        """Clasifica una transacción cruda en una categoría de la lista cerrada."""
        comercio_norm = self._normalize(transaction.comercio)

        # 1. Corrección previa del usuario (mayor autoridad: sobrescribe la regla).
        category = self._corrections.get((user_id, comercio_norm))
        if category is not None:
            return category

        # 2. Regla basada (palabra clave).
        category = MERCHANT_RULES.get(comercio_norm)
        if category is not None:
            return category

        # 3. Clasificador de lista cerrada (fallback).
        return self._closed_list_classify(comercio_norm)

    def record_correction(self, user_id: int, comercio: str, category: str) -> None:
        """Registra una corrección de usuario para un comercio.

        La corrección tiene autoridad sobre la regla y se consulta primero
        al clasificar transacciones futuras del mismo comercio y usuario.
        """
        if category not in EXPENSE_CATEGORIES:
            raise ValueError(f"Categoría no válida: {category}")
        self._corrections[(user_id, self._normalize(comercio))] = category

    @staticmethod
    def _normalize(comercio: str) -> str:
        return comercio.strip().upper()

    def _closed_list_classify(self, comercio_norm: str) -> str:
        for category in sorted(EXPENSE_CATEGORIES):
            if category.upper() in comercio_norm:
                return category
        return _CATEGORY_DEFAULT


# Instancia por defecto que expone el contracto de módulo del spec.
#
# CAVEAT: _default_service es estado mutable a nivel de módulo. record_user_correction
# lo muta en el lugar, por lo que todas las llamadas a classify_transaction /
# record_user_correction comparten la misma instancia y sus correcciones persisten
# entre llamadas (y entre pruebas). Para aislamiento, instancie ClassifierService
# directamente con sus propias correcciones en lugar de usar las funciones de módulo.
_default_service = ClassifierService()


def classify_transaction(transaction: TransactionRaw, user_id: int) -> str:
    """Clasifica una transacción cruda en una categoría de la lista cerrada."""
    return _default_service.classify_transaction(transaction, user_id)


def record_user_correction(user_id: int, comercio: str, category: str) -> None:
    """Registra una corrección de usuario para un comercio."""
    _default_service.record_correction(user_id, comercio, category)
