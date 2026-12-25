"""
Constantes compartidas de la aplicación FinControl.

Centraliza valores de referencia (listas cerradas, umbrales, etc.) para evitar
duplicar definiciones en varios módulos (p.. EXPENSE_CATEGORIES en el
clasificador de comercios y las tablas de categorías de Task 0.3).
"""

from __future__ import annotations

# Lista cerrada de categorías válidas para gastos (tablas de categorías, Task 0.3).
# Ninguna clasificación puede devolver una categoría fuera de este conjunto.
EXPENSE_CATEGORIES: frozenset[str] = frozenset(
    {
        "Alimentación",
        "Transporte",
        "Vivienda",
        "Salud",
        "Ocio",
        "Servicios",
        "Ropa",
        "Educación",
        "Otros",
    }
)
