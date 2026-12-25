"""
Tests for budget alerts (80% / 100% / high single purchase / installment interest).

Following TDD: tests define the expected behaviour; the alert service makes them pass.
"""

from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.protocols import (
    Budget,
    BudgetRepository,
    Debt,
    DebtRepository,
)
from app.repositories.sql_budget_repo import SQLBudgetRepo
from app.repositories.sql_debt_repo import SQLDebtRepo
from app.services.alert_service import AlertService
from app.services.budget_service import BudgetService


async def _make_alert_service(session: AsyncSession, user_id: int = 1) -> AlertService:
    budget_service = BudgetService(SQLBudgetRepo(session))
    debt_repo = SQLDebtRepo(session)
    return AlertService(
        user_id=user_id,
        budget_service=budget_service,
        debt_repo=debt_repo,
    )


async def _add_budget(
    session: AsyncSession,
    user_id: int,
    year: int,
    month: int,
    category: str,
    allocated: int,
    spent: int,
    threshold: int = 80,
) -> Budget:
    repo: BudgetRepository = SQLBudgetRepo(session)
    budget = await repo.add(
        user_id=user_id,
        period_start=date(year, month, 1),
        period_end=date(year, month, 28),
        category=category,
        allocated_amount=allocated,
        alert_threshold_pct=threshold,
    )
    await repo.update(budget.id, spent_amount=spent)
    return await repo.get_by_id(budget.id)  # type: ignore[return-value]


async def _add_debt(
    session: AsyncSession,
    user_id: int,
    name: str,
    balance: int,
    mv_rate: Decimal,
) -> Debt:
    repo: DebtRepository = SQLDebtRepo(session)
    return await repo.add(
        user_id=user_id,
        name=name,
        institution="Davivienda",
        debt_type="credit_card",
        original_amount=balance,
        current_balance=balance,
        ea_rate=Decimal("0.30"),
        mv_rate=mv_rate,
        daily_rate=Decimal("0.0007"),
        start_date=date(2024, 1, 1),
        due_date=date(2025, 1, 15),
        next_payment_date=date(2025, 1, 15),
    )


class TestCheckBudgetAlerts:
    """Tests for check_budget_alerts (80% warning, 100% exceeded)."""

    @pytest.mark.asyncio
    async def test_budget_alert_80_percent_warning(self, session: AsyncSession):
        """Category at 80% of limit -> WARNING status."""
        service = await _make_alert_service(session)
        await _add_budget(session, 1, 2025, 1, "Alimentación", 500_000, 400_000)

        alerts = await service.check_budget_alerts(1, 2025)

        assert len(alerts) == 1
        alert = alerts[0]
        assert alert.kind == "budget"
        assert alert.status == "WARNING"
        assert alert.category == "Alimentación"
        assert alert.amount == 400_000
        assert alert.limit == 500_000
        assert alert.percentage == 80.0

    @pytest.mark.asyncio
    async def test_budget_alert_100_percent_exceeded(self, session: AsyncSession):
        """Category at 100% of limit -> EXCEEDED status."""
        service = await _make_alert_service(session)
        await _add_budget(session, 1, 2025, 1, "Transporte", 200_000, 200_000)

        alerts = await service.check_budget_alerts(1, 2025)

        assert len(alerts) == 1
        alert = alerts[0]
        assert alert.kind == "budget"
        assert alert.status == "EXCEEDED"
        assert alert.category == "Transporte"
        assert alert.amount == 200_000
        assert alert.limit == 200_000
        assert alert.percentage == 100.0

    @pytest.mark.asyncio
    async def test_budget_alert_over_100_percent_exceeded(self, session: AsyncSession):
        """Category above 100% of limit -> EXCEEDED status."""
        service = await _make_alert_service(session)
        await _add_budget(session, 1, 2025, 1, "Ocio", 100_000, 150_000)

        alerts = await service.check_budget_alerts(1, 2025)

        assert len(alerts) == 1
        assert alerts[0].status == "EXCEEDED"
        assert alerts[0].percentage == 150.0

    @pytest.mark.asyncio
    async def test_budget_below_threshold_no_alert(self, session: AsyncSession):
        """Category below 80% -> no alert."""
        service = await _make_alert_service(session)
        await _add_budget(session, 1, 2025, 1, "Vivienda", 500_000, 300_000)

        alerts = await service.check_budget_alerts(1, 2025)

        assert alerts == []

    @pytest.mark.asyncio
    async def test_budget_just_below_80_percent_no_alert(self, session: AsyncSession):
        """Category at 79% -> no alert (boundary)."""
        service = await _make_alert_service(session)
        await _add_budget(session, 1, 2025, 1, "Salud", 100_000, 79_000)

        alerts = await service.check_budget_alerts(1, 2025)

        assert alerts == []

    @pytest.mark.asyncio
    async def test_multiple_budgets_mixed_alerts(self, session: AsyncSession):
        """Only budgets at/above threshold produce alerts."""
        service = await _make_alert_service(session)
        await _add_budget(session, 1, 2025, 1, "Alimentación", 500_000, 400_000)  # 80% W
        await _add_budget(session, 1, 2025, 1, "Transporte", 200_000, 200_000)  # 100% E
        await _add_budget(session, 1, 2025, 1, "Vivienda", 800_000, 500_000)  # 62% none

        alerts = await service.check_budget_alerts(1, 2025)

        assert len(alerts) == 2
        statuses = {a.status for a in alerts}
        assert statuses == {"WARNING", "EXCEEDED"}
        categories = {a.category for a in alerts}
        assert categories == {"Alimentación", "Transporte"}

    @pytest.mark.asyncio
    async def test_custom_threshold_respected(self, session: AsyncSession):
        """A budget with a custom alert threshold (90%) triggers at 90%."""
        service = await _make_alert_service(session)
        await _add_budget(session, 1, 2025, 1, "Ropa", 100_000, 90_000, threshold=90)

        alerts = await service.check_budget_alerts(1, 2025)

        assert len(alerts) == 1
        assert alerts[0].status == "WARNING"
        assert alerts[0].percentage == 90.0

    @pytest.mark.asyncio
    async def test_alerts_only_for_requested_month(self, session: AsyncSession):
        """Budgets from another month do not produce alerts."""
        service = await _make_alert_service(session)
        await _add_budget(session, 1, 2025, 1, "Enero", 100_000, 100_000)  # exceeded
        await _add_budget(session, 1, 2025, 2, "Febrero", 100_000, 100_000)  # exceeded

        alerts_jan = await service.check_budget_alerts(1, 2025)
        alerts_feb = await service.check_budget_alerts(2, 2025)

        assert len(alerts_jan) == 1
        assert alerts_jan[0].category == "Enero"
        assert len(alerts_feb) == 1
        assert alerts_feb[0].category == "Febrero"

    @pytest.mark.asyncio
    async def test_alerts_only_for_own_user(self, session: AsyncSession):
        """Budgets of another user do not produce alerts."""
        service = await _make_alert_service(session, user_id=1)
        repo: BudgetRepository = SQLBudgetRepo(session)
        budget = await repo.add(
            user_id=2,
            period_start=date(2025, 1, 1),
            period_end=date(2025, 1, 31),
            category="Ajeno",
            allocated_amount=100_000,
        )
        await repo.update(budget.id, spent_amount=100_000)

        alerts = await service.check_budget_alerts(1, 2025)

        assert alerts == []


class TestCheckHighPurchase:
    """Tests for check_high_purchase."""

    @pytest.mark.asyncio
    async def test_high_purchase_above_threshold(self, session: AsyncSession):
        """Purchase above threshold -> alert."""
        service = await _make_alert_service(session)

        alert = service.check_high_purchase(600_000, "Electrónica")

        assert alert is not None
        assert alert.kind == "high_purchase"
        assert alert.status == "WARNING"
        assert alert.category == "Electrónica"
        assert alert.amount == 600_000
        assert alert.limit == 500_000

    @pytest.mark.asyncio
    async def test_high_purchase_below_threshold_none(self, session: AsyncSession):
        """Purchase below threshold -> None."""
        service = await _make_alert_service(session)

        alert = service.check_high_purchase(400_000, "Alimentación")

        assert alert is None

    @pytest.mark.asyncio
    async def test_high_purchase_at_threshold_none(self, session: AsyncSession):
        """Purchase exactly at threshold -> None (only above triggers)."""
        service = await _make_alert_service(session)

        alert = service.check_high_purchase(500_000, "Alimentación")

        assert alert is None

    @pytest.mark.asyncio
    async def test_high_purchase_negative_or_zero_none(self, session: AsyncSession):
        """Non-positive amount -> None."""
        service = await _make_alert_service(session)

        assert service.check_high_purchase(0, "X") is None
        assert service.check_high_purchase(-100, "X") is None


class TestCheckInstallmentInterest:
    """Tests for check_installment_interest."""

    @pytest.mark.asyncio
    async def test_installment_interest_high_alert(self, session: AsyncSession):
        """High installment interest vs balance -> alert."""
        service = await _make_alert_service(session)
        await _add_debt(session, 1, "Tarjeta A", 5_000_000, Decimal("0.0215"))

        alert = await service.check_installment_interest(1, 12)

        assert alert is not None
        assert alert.kind == "installment_interest"
        assert alert.status == "WARNING"
        assert alert.category == "Tarjeta A"
        assert alert.limit == 5_000_000
        assert alert.percentage is not None and alert.percentage > 10

    @pytest.mark.asyncio
    async def test_installment_interest_low_none(self, session: AsyncSession):
        """Low installment interest vs balance -> None."""
        service = await _make_alert_service(session)
        await _add_debt(session, 1, "Tarjeta B", 1_000_000, Decimal("0.01"))

        alert = await service.check_installment_interest(1, 2)

        assert alert is None

    @pytest.mark.asyncio
    async def test_installment_interest_debt_not_found_none(self, session: AsyncSession):
        """Unknown debt id -> None."""
        service = await _make_alert_service(session)

        alert = await service.check_installment_interest(99999, 12)

        assert alert is None

    @pytest.mark.asyncio
    async def test_installment_interest_other_user_none(self, session: AsyncSession):
        """Debt belonging to another user -> None."""
        service = await _make_alert_service(session, user_id=1)
        await _add_debt(session, 2, "Ajeno", 5_000_000, Decimal("0.0215"))

        alert = await service.check_installment_interest(1, 12)

        assert alert is None

    @pytest.mark.asyncio
    async def test_installment_interest_zero_balance_none(self, session: AsyncSession):
        """Zero balance debt -> None."""
        service = await _make_alert_service(session)
        await _add_debt(session, 1, "Cero", 0, Decimal("0.0215"))

        alert = await service.check_installment_interest(1, 12)

        assert alert is None

    @pytest.mark.asyncio
    async def test_installment_interest_nonpositive_installments_none(self, session: AsyncSession):
        """Non-positive installment count -> None."""
        service = await _make_alert_service(session)
        await _add_debt(session, 1, "Tarjeta C", 5_000_000, Decimal("0.0215"))

        assert await service.check_installment_interest(1, 0) is None
        assert await service.check_installment_interest(1, -3) is None
