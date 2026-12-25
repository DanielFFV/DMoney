"""
Tests unitarios para app.integrations.gmail.validator.

TDD: definen el contrato de validación de extracciones LLM y fallan antes de
la implementación. Nunca se usan credenciales ni datos reales de correo.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from app.integrations.gmail.llm_fallback import LLMTransactionRaw
from app.integrations.gmail.validator import (
    ValidatedTransaction,
    ValidationError,
    validate_extraction,
)


def _raw(**overrides: object) -> LLMTransactionRaw:
    data: dict[str, object] = {
        "comercio": "EXITO",
        "monto_cop": 125000,
        "fecha_hora": "2025-01-15T10:00:00",
        "cuotas": 1,
    }
    data.update(overrides)
    return LLMTransactionRaw(**data)


def _futuro_iso() -> str:
    return (datetime.now(UTC) + timedelta(days=2)).isoformat()


# ---------------------------------------------------------------------------
# Casos válidos
# ---------------------------------------------------------------------------


def test_validacion_valida_devuelve_validated_transaction() -> None:
    """Una extracción válida se convierte en ValidatedTransaction."""
    resultado = validate_extraction(_raw())

    assert isinstance(resultado, ValidatedTransaction)
    assert resultado.monto_cop == 125000
    assert resultado.comercio == "EXITO"
    assert resultado.cuotas == 1


def test_validacion_sin_cuotas_es_valido() -> None:
    """Las cuotas son opcionales; si faltan, la validación sigue siendo válida."""
    resultado = validate_extraction(_raw(cuotas=None))

    assert isinstance(resultado, ValidatedTransaction)
    assert resultado.cuotas is None


# ---------------------------------------------------------------------------
# monto_cop
# ---------------------------------------------------------------------------


def test_validacion_monto_cero_es_invalido() -> None:
    """El monto debe ser mayor a cero."""
    resultado = validate_extraction(_raw(monto_cop=0))

    assert isinstance(resultado, ValidationError)


def test_validacion_monto_negativo_es_invalido() -> None:
    """Un monto negativo no es válido."""
    resultado = validate_extraction(_raw(monto_cop=-5000))

    assert isinstance(resultado, ValidationError)


def test_validacion_sin_monto_es_invalido() -> None:
    """Falta el monto obligatorio."""
    resultado = validate_extraction(_raw(monto_cop=None))

    assert isinstance(resultado, ValidationError)


# ---------------------------------------------------------------------------
# comercio
# ---------------------------------------------------------------------------


def test_validacion_comercio_muy_corto_es_invalido() -> None:
    """El comercio debe tener al menos dos caracteres."""
    resultado = validate_extraction(_raw(comercio="X"))

    assert isinstance(resultado, ValidationError)


def test_validacion_comercio_vacio_es_invalido() -> None:
    """Un comercio vacío no es válido."""
    resultado = validate_extraction(_raw(comercio=""))

    assert isinstance(resultado, ValidationError)


def test_validacion_comercio_none_es_invalido() -> None:
    """El comercio ausente no es válido."""
    resultado = validate_extraction(_raw(comercio=None))

    assert isinstance(resultado, ValidationError)


# ---------------------------------------------------------------------------
# fecha_hora
# ---------------------------------------------------------------------------


def test_validacion_fecha_futura_es_invalida() -> None:
    """Una fecha futura (más allá del margen) no es válida."""
    resultado = validate_extraction(_raw(fecha_hora=_futuro_iso()))

    assert isinstance(resultado, ValidationError)


def test_validacion_fecha_no_parseable_es_invalida() -> None:
    """Una fecha que no se parsea como ISO 8601 no es válida."""
    resultado = validate_extraction(_raw(fecha_hora="no-es-una-fecha"))

    assert isinstance(resultado, ValidationError)


def test_validacion_sin_fecha_es_invalida() -> None:
    """La fecha es obligatoria."""
    resultado = validate_extraction(_raw(fecha_hora=None))

    assert isinstance(resultado, ValidationError)


# ---------------------------------------------------------------------------
# cuotas
# ---------------------------------------------------------------------------


def test_validacion_cuotas_cero_es_invalido() -> None:
    """Las cuotas, si están presentes, deben ser al menos 1."""
    resultado = validate_extraction(_raw(cuotas=0))

    assert isinstance(resultado, ValidationError)


def test_validacion_cuotas_negativas_son_invalidas() -> None:
    """Cuotas negativas no son válidas."""
    resultado = validate_extraction(_raw(cuotas=-1))

    assert isinstance(resultado, ValidationError)
