"""
Validación de extracciones del LLM para el fallback de correo.

Convierte un :class:`app.integrations.gmail.llm_fallback.LLMTransactionRaw`
(salida cruda del LLM) en un :class:`ValidatedTransaction` aplicando reglas
de negocio: monto mayor a cero (COP), fecha cercana al recibo, largo del
comercio y cuotas válidas. Si alguna regla falla, devuelve un
:class:`ValidationError` y el correo se envía a revisión humana.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from pydantic import BaseModel, ConfigDict

from app.integrations.gmail.llm_fallback import LLMTransactionRaw

# Máxima tolerancia (en días) para una fecha de recibo en el futuro.
_MAX_FECHA_FUTURO_DIA = 1


@dataclass(frozen=True)
class ValidationError:
    """Resultado de validación fallida de una extracción LLM."""

    errors: tuple[str, ...]
    """Mensajes de error, uno por regla de negocio que falló."""

    @property
    def message(self) -> str:
        """Resumen legible de todos los errores de validación."""
        return "; ".join(self.errors)


class ValidatedTransaction(BaseModel):
    """Transacción validada, lista para guardarse en el dominio."""

    model_config = ConfigDict(extra="ignore")

    comercio: str
    monto_cop: int
    fecha_hora: datetime
    cuotas: int | None = None


def validate_extraction(
    raw: LLMTransactionRaw,
) -> ValidatedTransaction | ValidationError:
    """Valida una extracción cruda del LLM aplicando reglas de negocio.

    Reglas:
    * ``comercio`` obligatorio y con al menos 2 caracteres.
    * ``monto_cop`` entero COP mayor a cero.
    * ``fecha_hora`` parseable como ISO 8601 y no futura (más allá de un día
      de tolerancia).
    * ``cuotas``, si está presente, mayor o igual a 1.

    Returns:
        :class:`ValidatedTransaction` si pasa todas las reglas, o
        :class:`ValidationError` con el detalle de lo que falló.
    """
    errors: list[str] = []

    # Comercio: requerido y con longitud mínima.
    comercio = (raw.comercio or "").strip()
    if len(comercio) < 2:
        errors.append("comercio: debe tener al menos 2 caracteres")

    # Monto: entero COP mayor a cero.
    monto_cop = raw.monto_cop
    if monto_cop is None or monto_cop <= 0:
        errors.append("monto_cop: debe ser un entero COP mayor a cero")

    # Fecha: parseable y no futura (más allá del margen de tolerancia).
    fecha_hora: datetime | None = None
    if raw.fecha_hora is None:
        errors.append("fecha_hora: es obligatoria")
    else:
        try:
            fecha_hora = datetime.fromisoformat(raw.fecha_hora)
        except ValueError:
            errors.append("fecha_hora: no se pudo parsear como ISO 8601")
        else:
            if fecha_hora.tzinfo is None:
                fecha_hora = fecha_hora.replace(tzinfo=UTC)
            if fecha_hora > datetime.now(UTC) + timedelta(days=_MAX_FECHA_FUTURO_DIA):
                errors.append("fecha_hora: fecha futura fuera de margen")

    # Cuotas: si está presente, debe ser al menos 1.
    if raw.cuotas is not None and raw.cuotas < 1:
        errors.append("cuotas: debe ser mayor o igual a 1")

    if errors:
        return ValidationError(errors=tuple(errors))

    return ValidatedTransaction(
        comercio=comercio,
        monto_cop=monto_cop,
        fecha_hora=fecha_hora,
        cuotas=raw.cuotas,
    )
