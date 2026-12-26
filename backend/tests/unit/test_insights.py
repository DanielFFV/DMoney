"""
Tests for InsightsService (Task 5.4: AI insights on aggregated figures).

TDD: these tests fail before the service is implemented and pass afterwards.
They exercise behaviour through the real SQL repositories (an in-memory
SQLite database), not through mocks.

Covered interfaces:
- InsightsService.generate_monthly_summary(user_id, month, year) -> str
- InsightsService.detect_anomalies(user_id, month, year) -> list[Anomaly]
- InsightsService.suggest_budget_limits(user_id, month, year) -> dict

The LLM receives ONLY aggregated totals by category — never raw emails.  Anomaly
detection is pre-computed by code (IQR/z-score); the LLM only writes the
narrative summary.
"""

from datetime import date
from unittest.mock import AsyncMock

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.protocols import (
    Anomaly,
    ExpenseRepository,
    IncomeRepository,
    MonthCloseRepository,
)
from app.repositories.sql_expense_repo import SQLExpenseRepo
from app.repositories.sql_income_repo import SQLIncomeRepo
from app.repositories.sql_month_close_repo import SQLMonthCloseRepo
from app.services.insights_service import InsightsService

USER_ID = 1
USER_B = 2
YEAR = 2025
MONTH = 1


class _Repos:
    """Agrupa los repositorios sobre una misma sesión de prueba."""

    def __init__(self, session: AsyncSession) -> None:
        self.month_close: MonthCloseRepository = SQLMonthCloseRepo(session)
        self.expense: ExpenseRepository = SQLExpenseRepo(session)
        self.income: IncomeRepository = SQLIncomeRepo(session)

    def service(self, llm_client=None) -> InsightsService:
        return InsightsService(
            month_close_repo=self.month_close,
            expense_repo=self.expense,
            income_repo=self.income,
            llm_client=llm_client,
        )


async def _add_expense(
    repos: _Repos,
    user_id: int,
    year: int,
    month: int,
    day: int,
    amount: int,
    category: str = "Alimentación",
) -> None:
    await repos.expense.add(
        user_id=user_id,
        category=category,
        amount=amount,
        description=f"Gasto {category} {year}-{month:02d}-{day:02d}",
        date=date(year, month, day),
        merchant="Tienda Test",
    )


async def _add_income(
    repos: _Repos,
    user_id: int,
    year: int,
    month: int,
    day: int,
    amount: int,
    category: str = "Salario",
) -> None:
    await repos.income.add(
        user_id=user_id,
        category=category,
        amount=amount,
        description=f"Ingreso {category} {year}-{month:02d}-{day:02d}",
        date=date(year, month, day),
        source="Empresa Test",
    )


async def _add_month_close(
    repos: _Repos,
    user_id: int,
    year: int,
    month: int,
    total_income: int = 0,
    total_expenses: int = 0,
    net_savings: int = 0,
    total_debt_balance: int = 0,
    total_investment_value: int = 0,
    net_worth: int = 0,
) -> None:
    last_day = (date(year, month % 12 + 1, 1) - date(year, month, 1)).days if month < 12 else 31
    period_end = date(year, month, last_day)
    await repos.month_close.add(
        user_id=user_id,
        period_start=date(year, month, 1),
        period_end=period_end,
        total_income=total_income,
        total_expenses=total_expenses,
        net_savings=net_savings,
        total_debt_balance=total_debt_balance,
        total_investment_value=total_investment_value,
        net_worth=net_worth,
    )


# ── detect_anomalies ────────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_detect_anomalies_no_expenses_returns_empty(
    session: AsyncSession,
) -> None:
    """Sin gastos → lista de anomalías vacía."""
    repos = _Repos(session)
    service = repos.service()

    anomalies = await service.detect_anomalies(USER_ID, MONTH, YEAR)

    assert anomalies == []


@pytest.mark.asyncio
async def test_detect_anomalies_no_history_returns_empty(
    session: AsyncSession,
) -> None:
    """Gastos del mes actual pero sin historial previo → no hay anomalías
    (no se puede calcular IQR sin datos históricos)."""
    repos = _Repos(session)
    service = repos.service()
    await _add_expense(repos, USER_ID, YEAR, MONTH, 10, 500_000, "Alimentación")

    anomalies = await service.detect_anomalies(USER_ID, MONTH, YEAR)

    assert anomalies == []


@pytest.mark.asyncio
async def test_detect_anomalies_normal_spending_no_anomaly(
    session: AsyncSession,
) -> None:
    """Gasto dentro del rango histórico → sin anomalía."""
    repos = _Repos(session)
    service = repos.service()

    # Historial: tres meses previos con gasto estable alrededor de 400-500k
    for m in range(10, 13):  # Oct, Nov, Dec 2024
        await _add_expense(repos, USER_ID, 2024, m, 10, 450_000, "Alimentación")

    # Mes actual: gasto similar al historial
    await _add_expense(repos, USER_ID, YEAR, MONTH, 10, 480_000, "Alimentación")

    anomalies = await service.detect_anomalies(USER_ID, MONTH, YEAR)

    assert anomalies == []


@pytest.mark.asyncio
async def test_detect_anomalies_spike_detected(
    session: AsyncSession,
) -> None:
    """Pico de gasto muy por encima del historial → anomalía detectada."""
    repos = _Repos(session)
    service = repos.service()

    # Historial: tres meses previos con gasto estable de 400k
    for m in range(10, 13):
        await _add_expense(repos, USER_ID, 2024, m, 10, 400_000, "Alimentación")

    # Mes actual: gasto de 2.000.000 (5x el historial)
    await _add_expense(repos, USER_ID, YEAR, MONTH, 10, 2_000_000, "Alimentación")

    anomalies = await service.detect_anomalies(USER_ID, MONTH, YEAR)

    assert len(anomalies) == 1
    anomaly = anomalies[0]
    assert isinstance(anomaly, Anomaly)
    assert anomaly.category == "Alimentación"
    assert anomaly.amount == 2_000_000
    assert anomaly.expected == 400_000
    assert anomaly.severity in ("medium", "high")
    assert "Alimentación" in anomaly.message


@pytest.mark.asyncio
async def test_detect_anomalies_multiple_categories_only_anomalous(
    session: AsyncSession,
) -> None:
    """Solo la categoría con pico se reporta como anomalía."""
    repos = _Repos(session)
    service = repos.service()

    # Historial estable para ambas categorías
    for m in range(10, 13):
        await _add_expense(repos, USER_ID, 2024, m, 10, 300_000, "Alimentación")
        await _add_expense(repos, USER_ID, 2024, m, 10, 200_000, "Transporte")

    # Mes actual: Alimentación dispara, Transporte normal
    await _add_expense(repos, USER_ID, YEAR, MONTH, 10, 1_500_000, "Alimentación")
    await _add_expense(repos, USER_ID, YEAR, MONTH, 10, 210_000, "Transporte")

    anomalies = await service.detect_anomalies(USER_ID, MONTH, YEAR)

    assert len(anomalies) == 1
    assert anomalies[0].category == "Alimentación"


@pytest.mark.asyncio
async def test_detect_anomalies_user_scoping(
    session: AsyncSession,
) -> None:
    """Los gastos de otro usuario no generan anomalías para este usuario."""
    repos = _Repos(session)
    service = repos.service()

    # Historial para el usuario A
    for m in range(10, 13):
        await _add_expense(repos, USER_ID, 2024, m, 10, 400_000, "Alimentación")

    # Gasto enorme del usuario B en el mes actual (no debe afectar a A)
    await _add_expense(repos, USER_B, YEAR, MONTH, 10, 5_000_000, "Alimentación")

    # Gasto normal del usuario A
    await _add_expense(repos, USER_ID, YEAR, MONTH, 10, 420_000, "Alimentación")

    anomalies = await service.detect_anomalies(USER_ID, MONTH, YEAR)

    assert anomalies == []


# ── generate_monthly_summary ───────────────────────────────────────────────


@pytest.mark.asyncio
async def test_generate_monthly_summary_no_data(
    session: AsyncSession,
) -> None:
    """Sin datos de cierre → resumen con totales en cero."""
    repos = _Repos(session)
    service = repos.service()

    summary = await service.generate_monthly_summary(USER_ID, MONTH, YEAR)

    assert isinstance(summary, str)
    assert str(YEAR) in summary
    assert str(MONTH) in summary


@pytest.mark.asyncio
async def test_generate_monthly_summary_with_close_data(
    session: AsyncSession,
) -> None:
    """Con datos de cierre → resumen incluye ingresos, gastos y ahorro."""
    repos = _Repos(session)
    service = repos.service()
    await _add_month_close(
        repos,
        USER_ID,
        YEAR,
        MONTH,
        total_income=5_000_000,
        total_expenses=3_000_000,
        net_savings=2_000_000,
    )
    await _add_expense(repos, USER_ID, YEAR, MONTH, 10, 1_000_000, "Alimentación")
    await _add_expense(repos, USER_ID, YEAR, MONTH, 15, 500_000, "Transporte")
    await _add_income(repos, USER_ID, YEAR, MONTH, 25, 5_000_000, "Salario")

    summary = await service.generate_monthly_summary(USER_ID, MONTH, YEAR)

    assert isinstance(summary, str)
    assert "5.000.000" in summary or "5000000" in summary
    assert "3.000.000" in summary or "3000000" in summary
    assert "Alimentación" in summary


@pytest.mark.asyncio
async def test_generate_monthly_summary_llm_receives_only_aggregated_data(
    session: AsyncSession,
) -> None:
    """El LLM recibe únicamente totales agregados, nunca correos raw."""
    repos = _Repos(session)
    await _add_month_close(
        repos,
        USER_ID,
        YEAR,
        MONTH,
        total_income=5_000_000,
        total_expenses=3_000_000,
        net_savings=2_000_000,
    )
    await _add_expense(repos, USER_ID, YEAR, MONTH, 10, 1_000_000, "Alimentación")

    llm_client = AsyncMock()
    llm_client.complete = AsyncMock(return_value="Resumen generado por el LLM")
    service_with_llm = repos.service(llm_client=llm_client)

    await service_with_llm.generate_monthly_summary(USER_ID, MONTH, YEAR)

    # Verificar que el LLM fue llamado
    llm_client.complete.assert_awaited_once()
    call_args = llm_client.complete.await_args
    prompt = call_args[0][0] if call_args[0] else call_args[1].get("text", "")

    # El prompt debe contener totales agregados
    assert "5.000.000" in prompt or "5000000" in prompt
    # El prompt NO debe contener contenido de correo/raw emails
    assert "<correo>" not in prompt
    assert "gmail" not in prompt.lower()


# ── suggest_budget_limits ──────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_suggest_budget_limits_no_history_returns_empty(
    session: AsyncSession,
) -> None:
    """Sin historial → diccionario vacío de sugerencias."""
    repos = _Repos(session)
    service = repos.service()

    suggestions = await service.suggest_budget_limits(USER_ID, MONTH, YEAR)

    assert suggestions == {}


@pytest.mark.asyncio
async def test_suggest_budget_limits_with_history(
    session: AsyncSession,
) -> None:
    """Con historial de gastos → límites sugeridos por categoría."""
    repos = _Repos(session)
    service = repos.service()

    # Historial: tres meses previos con gasto estable por categoría
    for m in range(10, 13):
        await _add_expense(repos, USER_ID, 2024, m, 10, 400_000, "Alimentación")
        await _add_expense(repos, USER_ID, 2024, m, 10, 200_000, "Transporte")

    suggestions = await service.suggest_budget_limits(USER_ID, MONTH, YEAR)

    assert "Alimentación" in suggestions
    assert "Transporte" in suggestions
    # El límite sugerido debe estar cerca del promedio histórico (con buffer)
    assert suggestions["Alimentación"] >= 400_000
    assert suggestions["Transporte"] >= 200_000


@pytest.mark.asyncio
async def test_suggest_budget_limits_user_scoping(
    session: AsyncSession,
) -> None:
    """Las sugerencias solo consideran el historial del propio usuario."""
    repos = _Repos(session)
    service = repos.service()

    # Historial del usuario A
    await _add_expense(repos, USER_ID, 2024, 10, 10, 400_000, "Alimentación")
    # Historial del usuario B (muy diferente, no debe afectar a A)
    await _add_expense(repos, USER_B, 2024, 10, 10, 2_000_000, "Alimentación")

    suggestions = await service.suggest_budget_limits(USER_ID, MONTH, YEAR)

    assert suggestions.get("Alimentación", 0) < 1_000_000
