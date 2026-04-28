def cop(amount: float) -> str:
    """Formatea un número como moneda COP."""
    if amount < 0:
        return f"($\u00a0{abs(amount):,.0f})".replace(",", ".")
    return f"$\u00a0{amount:,.0f}".replace(",", ".")


def pct(rate: float, decimals: int = 2) -> str:
    return f"{rate * 100:.{decimals}f}%"


def month_name(month: int) -> str:
    names = ["", "Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio",
             "Julio", "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre"]
    return names[month]


def delta_color(value: float) -> str:
    """Retorna el color Rich según si el valor es positivo o negativo."""
    if value > 0:
        return "green"
    elif value < 0:
        return "red"
    return "yellow"
