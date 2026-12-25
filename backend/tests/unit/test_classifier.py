"""
Tests unitarios para app.services.classifier_service.

TDD: primero fallan, luego la implementación las hace pasar.
Prioridad del clasificador:
  1. Corrección previa del usuario (sobrescribe la regla).
  2. Mapa de reglas por palabra clave (comercio → categoría).
  3. Clasificador de lista cerrada (EXPENSE_CATEGORIES), fallback a "Otros".
"""

from datetime import UTC, datetime

import pytest

from app.domain.models.transaction import TransactionRaw
from app.services.classifier_service import (
    EXPENSE_CATEGORIES,
    MERCHANT_RULES,
    ClassifierService,
    classify_transaction,
)


def _raw(comercio: str = "EXITO") -> TransactionRaw:
    return TransactionRaw(
        comercio=comercio,
        monto_cop=50_000,
        fecha_hora=datetime(2025, 1, 15, 10, 0, 0, tzinfo=UTC),
        cuotas=1,
        gmail_message_id="msg-001",
        content_hash="a" * 64,
    )


class TestClassifierService:
    """Tests del clasificador usando una instancia aislada por prueba."""

    def test_rule_based_classification(self):
        # Supermercado EXITO → Gastos:Alimentación (regla)
        service = ClassifierService()
        category = service.classify_transaction(_raw("EXITO"), user_id=1)
        assert category == "Alimentación"

    def test_user_correction_overrides_rule(self):
        # STARBUCKS: la regla dice "Ocio", pero el usuario lo corrigió a "Alimentación".
        service = ClassifierService()
        service.record_correction(user_id=1, comercio="STARBUCKS", category="Alimentación")
        category = service.classify_transaction(_raw("STARBUCKS"), user_id=1)
        assert category == "Alimentación"

    def test_user_correction_is_per_user(self):
        # La corrección de un usuario no afecta a otro usuario.
        service = ClassifierService()
        service.record_correction(user_id=1, comercio="STARBUCKS", category="Alimentación")
        assert service.classify_transaction(_raw("STARBUCKS"), user_id=1) == "Alimentación"
        # Usuario 2 no tiene corrección: aplica la regla (STARBUCKS → Ocio).
        assert service.classify_transaction(_raw("STARBUCKS"), user_id=2) == "Ocio"

    def test_case_insensitive_matching(self):
        # El comercio se normaliza: mayúsculas/minúsculas y espacios alrededor no importan.
        service = ClassifierService()
        assert service.classify_transaction(_raw("exito"), user_id=1) == "Alimentación"
        assert service.classify_transaction(_raw("  EXITO  "), user_id=1) == "Alimentación"

    def test_unknown_merchant_falls_back_to_otros(self):
        # Comercio sin regla ni corrección: clasificador de lista cerrada → "Otros".
        service = ClassifierService()
        category = service.classify_transaction(_raw("COMERCIO DESCONOCIDO XYZ"), user_id=1)
        assert category == "Otros"

    def test_closed_list_match_in_merchant_name(self):
        # Fallback de lista cerrada: si el nombre del comercio contiene una categoría.
        service = ClassifierService()
        category = service.classify_transaction(_raw("FARMACIA SALUD CENTRO"), user_id=1)
        assert category == "Salud"

    def test_closed_list_fallback_no_rule(self):
        # Comercio sin regla ni corrección pero con token de categoría: lista cerrada.
        # "CENTRO SALUD" no está en MERCHANT_RULES; contiene "SALUD" → "Salud".
        service = ClassifierService()
        category = service.classify_transaction(_raw("CENTRO SALUD"), user_id=1)
        assert category == "Salud"

    def test_all_rule_categories_belong_to_closed_list(self):
        # Toda categoría devuelta por una regla debe estar en EXPENSE_CATEGORIES.
        for category in MERCHANT_RULES.values():
            assert category in EXPENSE_CATEGORIES

    def test_record_correction_invalid_category_raises(self):
        # No se puede registrar una corrección fuera de la lista cerrada.
        service = ClassifierService()
        with pytest.raises(ValueError, match="no válida"):
            service.record_correction(user_id=1, comercio="X", category="NoExiste")

    def test_classify_returns_closed_list_category(self):
        # El resultado siempre es una categoría de la lista cerrada.
        service = ClassifierService()
        category = service.classify_transaction(_raw("EXITO"), user_id=1)
        assert category in EXPENSE_CATEGORIES


class TestModuleLevelFunction:
    """Tests de la función de módulo classify_transaction (contracto del spec)."""

    def test_classify_transaction_returns_category(self):
        category = classify_transaction(_raw("EXITO"), user_id=1)
        assert category == "Alimentación"
        assert category in EXPENSE_CATEGORIES
