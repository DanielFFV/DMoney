"""
Cálculos financieros puros para FinControl.

Reglas:
- Dinero siempre como enteros COP o Decimal.
- Nunca float.
- Redondeo bancario (ROUND_HALF_EVEN).
- Funciones puras, sin efectos secundarios.
"""

from decimal import ROUND_HALF_EVEN, Decimal, getcontext

# Precisión suficiente para cálculos financieros
getcontext().prec = 28


def ea_to_mv(ea: Decimal) -> Decimal:
    """
    Convierte Tasa Efectiva Anual (EA) a Mensual Vencida (MV).
    
    EA = (1 + MV)^12 - 1
    MV = (1 + EA)^(1/12) - 1
    """
    if ea < 0:
        raise ValueError("EA no puede ser negativa")
    return (Decimal(1) + ea) ** (Decimal(1) / Decimal(12)) - Decimal(1)


def mv_to_ea(mv: Decimal) -> Decimal:
    """
    Convierte Tasa Mensual Vencida (MV) a Efectiva Anual (EA).
    
    EA = (1 + MV)^12 - 1
    """
    if mv < 0:
        raise ValueError("MV no puede ser negativa")
    return (Decimal(1) + mv) ** Decimal(12) - Decimal(1)


def ea_to_daily(ea: Decimal, days: int = 365) -> Decimal:
    """
    Convierte EA a tasa diaria.
    
    Diaria = (1 + EA)^(1/days) - 1
    """
    if ea < 0:
        raise ValueError("EA no puede ser negativa")
    if days <= 0:
        raise ValueError("Días debe ser positivo")
    return (Decimal(1) + ea) ** (Decimal(1) / Decimal(days)) - Decimal(1)


def calcular_cuota_fija(principal: int, mv: Decimal, n_cuotas: int) -> int:
    """
    Calcula la cuota fija mensual (sistema francés).
    
    Args:
        principal: Capital inicial en COP (entero)
        mv: Tasa mensual vencida (Decimal)
        n_cuotas: Número de cuotas
        
    Returns:
        Cuota mensual redondeada a entero COP (ROUND_HALF_EVEN)
    """
    if principal <= 0:
        raise ValueError("Principal debe ser positivo")
    if mv < 0:
        raise ValueError("Tasa no puede ser negativa")
    if n_cuotas <= 0:
        raise ValueError("Número de cuotas debe ser positivo")
    
    if mv == 0:
        # Sin interés: división entera con techo
        return (principal + n_cuotas - 1) // n_cuotas
    
    factor = mv * (Decimal(1) + mv) ** n_cuotas / ((Decimal(1) + mv) ** n_cuotas - Decimal(1))
    cuota = (Decimal(principal) * factor).quantize(Decimal('1'), rounding=ROUND_HALF_EVEN)
    
    # Verificar que el total pagado >= principal (para casos de tasa muy baja con redondeo)
    # Si la cuota redondeada resulta en total < principal, incrementar en 1
    if cuota * n_cuotas < principal:
        cuota += 1
    
    return int(cuota)


def tabla_amortizacion(principal: int, mv: Decimal, n_cuotas: int) -> list[dict]:
    """
    Genera tabla de amortización francesa (cuota fija).
    
    Returns:
        Lista de dicts con: cuota_num, cuota, interes, capital, saldo
        El último saldo SIEMPRE es 0.
    """
    if principal <= 0:
        raise ValueError("Principal debe ser positivo")
    if mv < 0:
        raise ValueError("Tasa no puede ser negativa")
    if n_cuotas <= 0:
        raise ValueError("Número de cuotas debe ser positivo")
    
    cuota = calcular_cuota_fija(principal, mv, n_cuotas)
    
    # Caso especial: tasa 0
    if mv == 0:
        # Reparto uniforme con techo en las primeras cuotas
        base = principal // n_cuotas
        resto = principal % n_cuotas
        tabla = []
        saldo = Decimal(principal)
        for i in range(1, n_cuotas + 1):
            capital = base + (1 if i <= resto else 0)
            saldo -= Decimal(capital)
            tabla.append({
                "cuota_num": i,
                "cuota": capital,
                "interes": 0,
                "capital": capital,
                "saldo": int(saldo),
            })
        assert tabla[-1]["saldo"] == 0
        return tabla
    
    saldo = Decimal(principal)
    tabla = []
    
    for i in range(1, n_cuotas + 1):
        interes = (saldo * mv).quantize(Decimal('1'), rounding=ROUND_HALF_EVEN)
        capital = Decimal(cuota) - interes
        
        # Asegurar que capital no sea negativo (por redondeo)
        if capital < 0:
            capital = Decimal(0)
        
        # Última cuota: ajustar para cerrar en cero exacto
        if i == n_cuotas or capital > saldo:
            capital = saldo
        
        saldo -= capital
        saldo_rounded = saldo.quantize(Decimal('1'), rounding=ROUND_HALF_EVEN)
        
        tabla.append({
            "cuota_num": i,
            "cuota": cuota,
            "interes": int(interes),
            "capital": int(capital),
            "saldo": int(saldo_rounded),
        })
    
    # Invariante: último saldo = 0
    assert tabla[-1]["saldo"] == 0, "Amortización debe terminar en cero"
    return tabla


def calcular_interes_total(principal: int, mv: Decimal, n_cuotas: int) -> int:
    """Calcula el total de intereses pagados."""
    tabla = tabla_amortizacion(principal, mv, n_cuotas)
    return sum(row["interes"] for row in tabla)


def redondear_cop(valor: Decimal) -> int:
    """Redondea un Decimal a entero COP usando redondeo bancario."""
    return int(valor.quantize(Decimal('1'), rounding=ROUND_HALF_EVEN))


def calcular_avalancha(deudas: list[dict], pago_extra: int) -> list[dict]:
    """
    Calcula estrategia de avalancha (pagar mayor tasa primero).
    
    Args:
        deudas: Lista de dicts con {id, nombre, saldo, tasa_mv, cuota_minima}
        pago_extra: Pago extra mensual disponible
        
    Returns:
        Plan de pagos ordenado por prioridad
    """
    # Ordenar por tasa descendente (avalancha)
    ordenadas = sorted(deudas, key=lambda d: d["tasa_mv"], reverse=True)
    
    plan = []
    for deuda in ordenadas:
        plan.append({
            "deuda_id": deuda["id"],
            "nombre": deuda["nombre"],
            "prioridad": len(plan) + 1,
            "pago_mensual": deuda["cuota_minima"] + (pago_extra if len(plan) == 0 else 0),
        })
    
    return plan