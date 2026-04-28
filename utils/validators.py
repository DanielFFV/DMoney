from core.exceptions import InvalidAmount, InvalidRate
from datetime import date


def validate_amount(value: float, label: str = "Monto") -> float:
    if value < 0:
        raise InvalidAmount(f"{label} no puede ser negativo: {value}")
    return value


def validate_rate_ea(rate: float) -> float:
    if not (0 < rate < 5):
        raise InvalidRate(f"Tasa EA debe estar entre 0 y 500%: {rate}")
    return rate


def validate_date_str(date_str: str) -> str:
    from datetime import datetime
    try:
        datetime.strptime(date_str, "%Y-%m-%d")
        return date_str
    except ValueError:
        raise ValueError(f"Fecha inválida, use YYYY-MM-DD: {date_str}")


def parse_cop(text: str) -> float:
    """Convierte '$1.200.000' o '1200000' → 1200000.0"""
    cleaned = text.replace("$", "").replace(".", "").replace(",", "").strip()
    try:
        return float(cleaned)
    except ValueError:
        raise InvalidAmount(f"Monto inválido: {text}")
