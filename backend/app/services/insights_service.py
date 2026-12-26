"""
AI insights service on aggregated monthly figures (Task 5.4).

Produces:
- generate_monthly_summary: narrative summary of the month built from
  aggregated totals by category.  The LLM receives ONLY aggregated numbers
  (totals by category, averages, etc.) — never raw emails or raw transaction
  text.  When no LLM client is configured, a deterministic rule-based summary
  is generated instead.
- detect_anomalies: code-based IQR/z-score anomaly detection on expense
  categories compared with historical spending.  No LLM involved.
- suggest_budget_limits: data-driven budget limit suggestions from historical
  spending averages per category.

All money as integers in COP.  No arithmetic in the LLM — the LLM only writes
the narrative from pre-aggregated numbers.
"""

from __future__ import annotations

import calendar
import statistics
from collections import defaultdict
from collections.abc import Sequence
from datetime import date
from typing import Any, Protocol

from app.repositories.protocols import (
    Anomaly,
    Expense,
    ExpenseRepository,
    Income,
    IncomeRepository,
    MonthClose,
    MonthCloseRepository,
)

# Cuántos meses de historial se usan para detección de anomalías y sugerencias.
HISTORY_MONTHS = 3
# Mínimo de meses de historial necesarios para calcular IQR/z-score.
MIN_HISTORY_MONTHS = 2
# Factor del buffer para sugerir límites de presupuesto (10 % sobre el promedio).
BUDGET_BUFFER_FACTOR = 1.10
# Multiplicador del IQR para el límite superior (regla clásica de Tukey).
IQR_FACTOR = 1.5
# Umbral de severidad: por encima de upper_bound * 2 se considera "high".
HIGH_SEVERITY_MULTIPLIER = 2.0
# Desviación mínima relativa sobre el esperado para considerar anomalía.
# Evita flaggear variaciones menores cuando el historial tiene varianza cero.
ANOMALY_MIN_RELATIVE = 1.20


class _LLMClient(Protocol):
    """Interfaz mínima para un cliente de LLM generador de resúmenes."""

    def complete(self, text: str) -> str | None:
        """Devuelve el texto generado por el LLM, o None si falla."""
        ...


def _period_bounds(year: int, month: int) -> tuple[date, date]:
    """Devuelve (primer día, último día) del mes/año dados."""
    return date(year, month, 1), date(year, month, calendar.monthrange(year, month)[1])


def _previous_month(year: int, month: int) -> tuple[int, int]:
    """Devuelve el (año, mes) del mes inmediato anterior."""
    if month == 1:
        return year - 1, 12
    return year, month - 1


def _format_cop(amount: int) -> str:
    """Formatea un monto en COP con separador de miles (puntos)."""
    return f"{amount:,} COP".replace(",", ".")


def _expenses_by_category(expenses: Sequence[Expense]) -> dict[str, int]:
    """Agrupa los gastos por categoría y devuelve {categoria: total}."""
    totals: dict[str, int] = defaultdict(int)
    for exp in expenses:
        totals[exp.category] += exp.amount
    return dict(totals)


def _incomes_by_category(incomes: Sequence[Income]) -> dict[str, int]:
    """Agrupa los ingresos por categoría y devuelve {categoria: total}."""
    totals: dict[str, int] = defaultdict(int)
    for inc in incomes:
        totals[inc.category] += inc.amount
    return dict(totals)


def _compute_iqr_bounds(values: list[int]) -> tuple[float, float, float]:
    """Devuelve (Q1, Q3, upper_bound) para una lista de valores."""
    sorted_values = sorted(values)
    n = len(sorted_values)
    q1 = statistics.median(sorted_values[: n // 2])
    q3 = statistics.median(sorted_values[(n + 1) // 2 :])
    iqr = q3 - q1
    upper_bound = q3 + IQR_FACTOR * iqr
    return q1, q3, upper_bound


class InsightsService:
    """AI insights on aggregated monthly figures."""

    def __init__(
        self,
        month_close_repo: MonthCloseRepository,
        expense_repo: ExpenseRepository,
        income_repo: IncomeRepository | None = None,
        llm_client: _LLMClient | None = None,
    ) -> None:
        self._month_close_repo = month_close_repo
        self._expense_repo = expense_repo
        self._income_repo = income_repo
        self._llm_client = llm_client

    # ── generate_monthly_summary ──────────────────────────────────────

    async def generate_monthly_summary(self, user_id: int, month: int, year: int) -> str:
        """Genera un resumen narrativo del mes a partir de datos agregados.

        Consulta el cierre mensual (Task 5.2) y los gastos/ingresos por
        categoría del mes.  Si hay un cliente LLM configurado, le envía solo
        los totales agregados (nunca correos ni transacciones crudas) y
        devuelve su respuesta.  Si no hay cliente LLM, genera un resumen
        determinista basado en reglas.
        """
        _ = _period_bounds(year, month)

        # Datos de cierre mensual (Task 5.2).
        close: MonthClose | None = await self._month_close_repo.get_monthly(user_id, year, month)

        total_income = close.total_income if close else 0
        total_expenses = close.total_expenses if close else 0
        net_savings = close.net_savings if close else (total_income - total_expenses)

        # Si no hay cierre, calcular totales desde los repositorios.
        if close is None:
            if self._income_repo is not None:
                incomes = await self._income_repo.get_monthly(user_id, year, month)
                total_income = sum(inc.amount for inc in incomes)
            expenses = await self._expense_repo.get_monthly(user_id, year, month)
            total_expenses = sum(exp.amount for exp in expenses)
            net_savings = total_income - total_expenses

        # Gastos e ingresos por categoría para el mes actual.
        expenses = await self._expense_repo.get_monthly(user_id, year, month)
        expenses_by_cat = _expenses_by_category(expenses)

        incomes_by_cat: dict[str, int] = {}
        if self._income_repo is not None:
            incomes = await self._income_repo.get_monthly(user_id, year, month)
            incomes_by_cat = _incomes_by_category(incomes)

        # Datos agregados para el LLM (solo totales, nunca datos crudos).
        aggregated = {
            "year": year,
            "month": month,
            "total_income": total_income,
            "total_expenses": total_expenses,
            "net_savings": net_savings,
            "expenses_by_category": expenses_by_cat,
            "incomes_by_category": incomes_by_cat,
        }

        # Intentar LLM primero.
        if self._llm_client is not None:
            prompt = self._build_llm_prompt(aggregated)
            result = await self._call_llm(prompt)
            if result:
                return result

        # Fallback determinista.
        return self._build_deterministic_summary(aggregated)

    # ── detect_anomalies ──────────────────────────────────────────────

    async def detect_anomalies(self, user_id: int, month: int, year: int) -> list[Anomaly]:
        """Detecta anomalías en el gasto por categoría usando IQR.

        Compara el gasto de cada categoría en el mes actual con el historial
        de los últimos HISTORY_MONTHS meses.  Una categoría se marca como
        anomalía cuando su gasto actual supera el límite superior de IQR
        (Q3 + 1.5 * IQR).  Es un cálculo puro de código; no interviene el LLM.
        """
        # Gastos del mes actual por categoría.
        current_expenses = await self._expense_repo.get_monthly(user_id, year, month)
        current_by_cat = _expenses_by_category(current_expenses)

        if not current_by_cat:
            return []

        # Historial de gastos por categoría (meses previos).
        historical_by_cat: dict[str, list[int]] = defaultdict(list)
        hist_year, hist_month = year, month
        for _ in range(HISTORY_MONTHS):
            hist_year, hist_month = _previous_month(hist_year, hist_month)
            hist_expenses = await self._expense_repo.get_monthly(user_id, hist_year, hist_month)
            hist_by_cat = _expenses_by_category(hist_expenses)
            for cat, total in hist_by_cat.items():
                historical_by_cat[cat].append(total)

        anomalies: list[Anomaly] = []
        for category, current_amount in current_by_cat.items():
            history = historical_by_cat.get(category, [])
            if len(history) < MIN_HISTORY_MONTHS:
                # No hay suficiente historial para calcular IQR.
                continue

            _, _, upper_bound = _compute_iqr_bounds(history)
            expected = int(statistics.median(history))

            # Umbral doble: debe superar el límite de IQR Y una desviación
            # mínima relativa sobre el esperado (evita falsos positivos con
            # historial de varianza cero).
            if current_amount > upper_bound and current_amount > expected * ANOMALY_MIN_RELATIVE:
                if current_amount > upper_bound * HIGH_SEVERITY_MULTIPLIER:
                    severity = "high"
                else:
                    severity = "medium"
                message = (
                    f"Gasto en '{category}' de {_format_cop(current_amount)} "
                    f"supera el umbral histórico esperado "
                    f"({_format_cop(expected)})."
                )
                anomalies.append(
                    Anomaly(
                        category=category,
                        amount=current_amount,
                        expected=expected,
                        severity=severity,
                        message=message,
                    )
                )

        return anomalies

    # ── suggest_budget_limits ─────────────────────────────────────────

    async def suggest_budget_limits(self, user_id: int, month: int, year: int) -> dict[str, int]:
        """Sugiere límites de presupuesto por categoría desde el historial.

        Para cada categoría con historial de gasto, sugiere un límite igual
        al promedio mensual histórico multiplicado por un buffer del 10 %.
        Las categorías sin historial se omiten.
        """
        # Historial de gastos por categoría (meses previos, sin incluir el mes actual).
        historical_by_cat: dict[str, list[int]] = defaultdict(list)
        hist_year, hist_month = year, month
        for _ in range(HISTORY_MONTHS):
            hist_year, hist_month = _previous_month(hist_year, hist_month)
            hist_expenses = await self._expense_repo.get_monthly(user_id, hist_year, hist_month)
            hist_by_cat = _expenses_by_category(hist_expenses)
            for cat, total in hist_by_cat.items():
                historical_by_cat[cat].append(total)

        suggestions: dict[str, int] = {}
        for category, totals in historical_by_cat.items():
            if not totals:
                continue
            average = statistics.mean(totals)
            suggested = int(average * BUDGET_BUFFER_FACTOR)
            suggestions[category] = suggested

        return suggestions

    # ── Private helpers ───────────────────────────────────────────────

    def _build_llm_prompt(self, aggregated: dict[str, Any]) -> str:
        """Construye el prompt para el LLM con solo datos agregados."""
        lines: list[str] = [
            "Resume las finanzas del mes con los siguientes datos agregados:",
            f"Año: {aggregated['year']}, Mes: {aggregated['month']}",
            f"Ingresos totales: {aggregated['total_income']} COP",
            f"Gastos totales: {aggregated['total_expenses']} COP",
            f"Ahorro neto: {aggregated['net_savings']} COP",
            "",
            "Gastos por categoría:",
        ]
        for cat, amount in sorted(aggregated["expenses_by_category"].items(), key=lambda x: -x[1]):
            lines.append(f"  - {cat}: {amount} COP")
        if aggregated["incomes_by_category"]:
            lines.append("")
            lines.append("Ingresos por categoría:")
            for cat, amount in sorted(
                aggregated["incomes_by_category"].items(), key=lambda x: -x[1]
            ):
                lines.append(f"  - {cat}: {amount} COP")
        lines.append("")
        lines.append(
            "Escribe un resumen breve y claro en español (máximo 300 tokens). "
            "No inventes datos; usa solo los valores proporcionados."
        )
        return "\n".join(lines)

    async def _call_llm(self, prompt: str) -> str | None:
        """Llama al cliente LLM si está configurado.

        Soporta clientes síncronos y asíncronos.  Devuelve None si no hay
        cliente o si la llamada falla.
        """
        if self._llm_client is None:
            return None
        try:
            result: Any = self._llm_client.complete(prompt)  # type: ignore[ann401]
            if hasattr(result, "__await__"):
                result = await result
            return result if isinstance(result, str) else None
        except Exception:
            return None

    def _build_deterministic_summary(self, aggregated: dict[str, Any]) -> str:
        """Construye un resumen determinista basado en reglas (sin LLM)."""
        year = aggregated["year"]
        month = aggregated["month"]
        total_income = aggregated["total_income"]
        total_expenses = aggregated["total_expenses"]
        net_savings = aggregated["net_savings"]

        month_name = date(year, month, 1).strftime("%B %Y")
        savings_rate = (net_savings / total_income * 100) if total_income > 0 else 0.0

        lines: list[str] = [
            f"Resumen mensual {month:02d}/{year} ({month_name}):",
            f"- Ingresos totales: {_format_cop(total_income)}",
            f"- Gastos totales: {_format_cop(total_expenses)}",
            f"- Ahorro neto: {_format_cop(net_savings)} ({savings_rate:.1f}%)",
        ]

        if aggregated["expenses_by_category"]:
            lines.append("- Gastos por categoría:")
            for cat, amount in sorted(
                aggregated["expenses_by_category"].items(), key=lambda x: -x[1]
            ):
                pct = (amount / total_expenses * 100) if total_expenses > 0 else 0.0
                lines.append(f"  * {cat}: {_format_cop(amount)} ({pct:.0f}%)")

        if aggregated["incomes_by_category"]:
            lines.append("- Ingresos por categoría:")
            for cat, amount in sorted(
                aggregated["incomes_by_category"].items(), key=lambda x: -x[1]
            ):
                lines.append(f"  * {cat}: {_format_cop(amount)}")

        return "\n".join(lines)
