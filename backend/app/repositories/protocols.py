"""
Repository Protocols (Interfaces) for FinControl Domain Aggregates.

These protocols define the contract that all repository implementations must follow.
Using Protocol classes enables dependency inversion and makes testing easier.
"""

from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from typing import Protocol, Optional, Sequence
from abc import abstractmethod


# =============================================================================
# Domain Models (returned by repositories - not ORM models)
# =============================================================================

@dataclass
class Income:
    """Domain model for income."""
    id: int
    user_id: int
    amount: int
    exchange_rate: Optional[Decimal]
    currency: str
    description: str
    category: str
    source: str
    is_recurring: bool
    frequency: Optional[str]
    received_at: datetime
    expected_at: Optional[datetime]
    gmail_message_id: Optional[str]
    content_hash: Optional[str]
    notes: Optional[str]
    created_at: datetime
    updated_at: datetime


@dataclass
class Expense:
    """Domain model for expense."""
    id: int
    user_id: int
    amount: int
    exchange_rate: Optional[Decimal]
    currency: str
    description: str
    category: str
    subcategory: Optional[str]
    merchant: Optional[str]
    payment_method: Optional[str]
    installments: Optional[int]
    current_installment: Optional[int]
    is_recurring: bool
    frequency: Optional[str]
    spent_at: datetime
    gmail_message_id: Optional[str]
    content_hash: Optional[str]
    notes: Optional[str]
    created_at: datetime
    updated_at: datetime


@dataclass
class Debt:
    """Domain model for debt."""
    id: int
    user_id: int
    name: str
    institution: str
    debt_type: str
    original_amount: int
    current_balance: int
    ea_rate: Decimal
    mv_rate: Decimal
    daily_rate: Decimal
    monthly_fee: Optional[int]
    insurance_fee: Optional[int]
    start_date: datetime
    due_date: date
    next_payment_date: date
    end_date: Optional[date]
    total_installments: Optional[int]
    paid_installments: int
    installment_amount: Optional[int]
    minimum_payment: Optional[int]
    minimum_payment_pct: Optional[Decimal]
    is_active: bool
    is_closed: bool
    closed_at: Optional[datetime]
    avalanche_priority: int
    notes: Optional[str]
    created_at: datetime
    updated_at: datetime


@dataclass
class Investment:
    """Domain model for investment."""
    id: int
    user_id: int
    name: str
    institution: str
    investment_type: str
    invested_amount: int
    current_value: int
    ea_return: Optional[Decimal]
    mv_return: Optional[Decimal]
    start_date: date
    maturity_date: Optional[date]
    last_valuation_date: Optional[date]
    is_active: bool
    is_liquid: bool
    total_returns: int
    notes: Optional[str]
    created_at: datetime
    updated_at: datetime


@dataclass
class Budget:
    """Domain model for budget."""
    id: int
    user_id: int
    period_start: date
    period_end: date
    category: str
    subcategory: Optional[str]
    allocated_amount: int
    spent_amount: int
    alert_threshold_pct: int
    alert_triggered: bool
    notes: Optional[str]
    created_at: datetime
    updated_at: datetime


@dataclass(frozen=True)
class Alert:
    """Domain model for a budget/purchase alert.

    Produced by the alert service to notify the user about budget
    consumption milestones (80% warning, 100% exceeded), high single
    purchases and high installment interest.
    """

    kind: str
    """Alert category: 'budget', 'high_purchase' or 'installment_interest'."""

    status: str
    """Severity: 'WARNING' or 'EXCEEDED'."""

    category: Optional[str]
    """Category or debt name the alert refers to, when applicable."""

    message: str
    """Human readable alert message."""

    amount: int
    """Amount involved in the alert, in COP (integer)."""

    limit: Optional[int]
    """Threshold/limit compared against, in COP, when applicable."""

    percentage: Optional[float]
    """Percentage involved in the alert, when applicable."""


@dataclass
class Payslip:
    """Domain model for payslip."""
    id: int
    user_id: int
    period_start: date
    period_end: date
    payment_date: date
    employer_name: str
    employer_nit: Optional[str]
    basic_salary: int
    transport_allowance: int
    overtime_day: int
    overtime_night: int
    overtime_holiday: int
    bonus: int
    commissions: int
    other_earnings: int
    total_earnings: int
    health_contribution: int
    pension_contribution: int
    solidarity_pension_fund: int
    withholding_tax: int
    union_dues: int
    loan_installments: int
    other_deductions: int
    total_deductions: int
    net_payment: int
    smmlv_value: int
    aux_transporte_value: int
    uvt_value: int
    days_worked: int
    gmail_message_id: Optional[str]
    content_hash: Optional[str]
    parser_version: str
    llm_used: bool
    validation_status: str
    notes: Optional[str]
    created_at: datetime
    updated_at: datetime


@dataclass
class Bill:
    """Domain model for bill."""
    id: int
    user_id: int
    name: str
    provider: str
    bill_type: str
    amount: int
    currency: str
    billing_cycle_start: date
    billing_cycle_end: date
    due_date: date
    frequency: str
    is_active: bool
    is_paid: bool
    paid_at: Optional[datetime]
    paid_amount: Optional[int]
    payment_method: Optional[str]
    auto_pay: bool
    reminder_days_before: int
    reminder_sent: bool
    gmail_message_id: Optional[str]
    content_hash: Optional[str]
    notes: Optional[str]
    created_at: datetime
    updated_at: datetime


@dataclass
class CashFlow:
    """Domain model for cash flow."""
    id: int
    user_id: int
    projection_date: date
    flow_type: str
    category: str
    description: str
    amount: int
    running_balance: int
    is_projected: bool
    is_confirmed: bool
    confirmed_at: Optional[datetime]
    source_type: Optional[str]
    source_id: Optional[int]
    notes: Optional[str]
    created_at: datetime
    updated_at: datetime


@dataclass
class Anomaly:
    """Domain model for an anomaly detected in monthly figures.

    Produced by the insights service when a category's spending in the current
    month deviates significantly from its historical pattern (IQR/z-score).
    """

    category: str
    """Expense category where the anomaly was detected."""

    amount: int
    """Actual amount spent in the current month, in COP (integer)."""

    expected: int
    """Expected amount based on historical average, in COP (integer)."""

    severity: str
    """Severity level: 'low', 'medium', or 'high'."""

    message: str
    """Human-readable description of the anomaly."""


@dataclass
class MonthClose:
    """Domain model for month close."""
    id: int
    user_id: int
    period_start: date
    period_end: date
    total_income: int
    salary_income: int
    freelance_income: int
    investment_income: int
    other_income: int
    total_expenses: int
    fixed_expenses: int
    variable_expenses: int
    debt_payments: int
    investment_contributions: int
    net_savings: int
    savings_rate: Decimal
    total_debt_balance: int
    debt_paid_this_month: int
    total_investment_value: int
    investment_returns: int
    net_worth: int
    net_worth_change: int
    is_closed: bool
    closed_at: Optional[datetime]
    notes: Optional[str]
    created_at: datetime
    updated_at: datetime


# =============================================================================
# Repository Protocols
# =============================================================================

class IncomeRepository(Protocol):
    """Protocol for Income repository."""
    
    @abstractmethod
    async def add(
        self,
        user_id: int,
        category: str,
        amount: int,
        description: str,
        date: date,
        source: str,
        exchange_rate: Optional[Decimal] = None,
        currency: str = "COP",
        is_recurring: bool = False,
        frequency: Optional[str] = None,
        expected_at: Optional[datetime] = None,
        gmail_message_id: Optional[str] = None,
        content_hash: Optional[str] = None,
        notes: Optional[str] = None,
    ) -> Income:
        """Add a new income record."""
        ...
    
    @abstractmethod
    async def get_by_id(self, income_id: int) -> Optional[Income]:
        """Get income by ID."""
        ...
    
    @abstractmethod
    async def get_monthly(self, user_id: int, year: int, month: int) -> Sequence[Income]:
        """Get all incomes for a specific month."""
        ...
    
    @abstractmethod
    async def update(
        self,
        income_id: int,
        **kwargs,
    ) -> Optional[Income]:
        """Update an income record."""
        ...
    
    @abstractmethod
    async def delete(self, income_id: int) -> bool:
        """Delete an income record."""
        ...
    
    @abstractmethod
    async def get_total(
        self,
        user_id: int,
        start_date: date,
        end_date: date,
    ) -> int:
        """Get total income for a date range."""
        ...


class ExpenseRepository(Protocol):
    """Protocol for Expense repository."""
    
    @abstractmethod
    async def add(
        self,
        user_id: int,
        category: str,
        amount: int,
        description: str,
        date: date,
        merchant: Optional[str] = None,
        exchange_rate: Optional[Decimal] = None,
        currency: str = "COP",
        subcategory: Optional[str] = None,
        payment_method: Optional[str] = None,
        installments: Optional[int] = None,
        current_installment: Optional[int] = None,
        is_recurring: bool = False,
        frequency: Optional[str] = None,
        gmail_message_id: Optional[str] = None,
        content_hash: Optional[str] = None,
        notes: Optional[str] = None,
    ) -> Expense:
        """Add a new expense record."""
        ...
    
    @abstractmethod
    async def get_by_id(self, expense_id: int) -> Optional[Expense]:
        """Get expense by ID."""
        ...
    
    @abstractmethod
    async def get_monthly(self, user_id: int, year: int, month: int) -> Sequence[Expense]:
        """Get all expenses for a specific month."""
        ...
    
    @abstractmethod
    async def update(
        self,
        expense_id: int,
        **kwargs,
    ) -> Optional[Expense]:
        """Update an expense record."""
        ...
    
    @abstractmethod
    async def delete(self, expense_id: int) -> bool:
        """Delete an expense record."""
        ...
    
    @abstractmethod
    async def get_total(
        self,
        user_id: int,
        start_date: date,
        end_date: date,
    ) -> int:
        """Get total expenses for a date range."""
        ...


class DebtRepository(Protocol):
    """Protocol for Debt repository."""
    
    @abstractmethod
    async def add(
        self,
        user_id: int,
        name: str,
        institution: str,
        debt_type: str,
        original_amount: int,
        current_balance: int,
        ea_rate: Decimal,
        mv_rate: Decimal,
        daily_rate: Decimal,
        start_date: date,
        due_date: date,
        next_payment_date: date,
        monthly_fee: Optional[int] = None,
        insurance_fee: Optional[int] = None,
        end_date: Optional[date] = None,
        total_installments: Optional[int] = None,
        installment_amount: Optional[int] = None,
        minimum_payment: Optional[int] = None,
        minimum_payment_pct: Optional[Decimal] = None,
        avalanche_priority: int = 0,
        notes: Optional[str] = None,
    ) -> Debt:
        """Add a new debt record."""
        ...
    
    @abstractmethod
    async def get_by_id(self, debt_id: int) -> Optional[Debt]:
        """Get debt by ID."""
        ...
    
    @abstractmethod
    async def get_monthly(self, user_id: int, year: int, month: int) -> Sequence[Debt]:
        """Get all active debts for a specific month."""
        ...
    
    @abstractmethod
    async def get_active(self, user_id: int) -> Sequence[Debt]:
        """Get all active debts for a user."""
        ...
    
    @abstractmethod
    async def update(
        self,
        debt_id: int,
        **kwargs,
    ) -> Optional[Debt]:
        """Update a debt record."""
        ...
    
    @abstractmethod
    async def delete(self, debt_id: int) -> bool:
        """Delete a debt record."""
        ...
    
    @abstractmethod
    async def get_total(
        self,
        user_id: int,
    ) -> int:
        """Get total debt balance for a user."""
        ...


class InvestmentRepository(Protocol):
    """Protocol for Investment repository."""
    
    @abstractmethod
    async def add(
        self,
        user_id: int,
        name: str,
        institution: str,
        investment_type: str,
        invested_amount: int,
        current_value: int,
        start_date: date,
        ea_return: Optional[Decimal] = None,
        mv_return: Optional[Decimal] = None,
        maturity_date: Optional[date] = None,
        is_liquid: bool = True,
        notes: Optional[str] = None,
    ) -> Investment:
        """Add a new investment record."""
        ...
    
    @abstractmethod
    async def get_by_id(self, investment_id: int) -> Optional[Investment]:
        """Get investment by ID."""
        ...
    
    @abstractmethod
    async def get_monthly(self, user_id: int, year: int, month: int) -> Sequence[Investment]:
        """Get all active investments for a specific month."""
        ...
    
    @abstractmethod
    async def get_active(self, user_id: int) -> Sequence[Investment]:
        """Get all active investments for a user."""
        ...
    
    @abstractmethod
    async def update(
        self,
        investment_id: int,
        **kwargs,
    ) -> Optional[Investment]:
        """Update an investment record."""
        ...
    
    @abstractmethod
    async def delete(self, investment_id: int) -> bool:
        """Delete an investment record."""
        ...
    
    @abstractmethod
    async def get_total_value(self, user_id: int) -> int:
        """Get total investment value for a user."""
        ...


class BudgetRepository(Protocol):
    """Protocol for Budget repository."""
    
    @abstractmethod
    async def add(
        self,
        user_id: int,
        period_start: date,
        period_end: date,
        category: str,
        allocated_amount: int,
        subcategory: Optional[str] = None,
        alert_threshold_pct: int = 80,
        notes: Optional[str] = None,
    ) -> Budget:
        """Add a new budget record."""
        ...
    
    @abstractmethod
    async def get_by_id(self, budget_id: int) -> Optional[Budget]:
        """Get budget by ID."""
        ...
    
    @abstractmethod
    async def get_monthly(self, user_id: int, year: int, month: int) -> Sequence[Budget]:
        """Get all budgets for a specific month."""
        ...
    
    @abstractmethod
    async def get_by_period_category(
        self,
        user_id: int,
        period_start: date,
        category: str,
        subcategory: Optional[str] = None,
    ) -> Optional[Budget]:
        """Get budget for a specific period and category."""
        ...
    
    @abstractmethod
    async def update(
        self,
        budget_id: int,
        **kwargs,
    ) -> Optional[Budget]:
        """Update a budget record."""
        ...
    
    @abstractmethod
    async def delete(self, budget_id: int) -> bool:
        """Delete a budget record."""
        ...
    
    @abstractmethod
    async def get_total_allocated(self, user_id: int, period_start: date, period_end: date) -> int:
        """Get total allocated budget for a period."""
        ...


class PayslipRepository(Protocol):
    """Protocol for Payslip repository."""
    
    @abstractmethod
    async def add(
        self,
        user_id: int,
        period_start: date,
        period_end: date,
        payment_date: date,
        employer_name: str,
        basic_salary: int,
        transport_allowance: int,
        total_earnings: int,
        health_contribution: int,
        pension_contribution: int,
        total_deductions: int,
        net_payment: int,
        smmlv_value: int,
        aux_transporte_value: int,
        uvt_value: int,
        days_worked: int,
        employer_nit: Optional[str] = None,
        overtime_day: int = 0,
        overtime_night: int = 0,
        overtime_holiday: int = 0,
        bonus: int = 0,
        commissions: int = 0,
        other_earnings: int = 0,
        solidarity_pension_fund: int = 0,
        withholding_tax: int = 0,
        union_dues: int = 0,
        loan_installments: int = 0,
        other_deductions: int = 0,
        gmail_message_id: Optional[str] = None,
        content_hash: Optional[str] = None,
        parser_version: str = "v1",
        llm_used: bool = False,
        validation_status: str = "pending",
        notes: Optional[str] = None,
    ) -> Payslip:
        """Add a new payslip record."""
        ...
    
    @abstractmethod
    async def get_by_id(self, payslip_id: int) -> Optional[Payslip]:
        """Get payslip by ID."""
        ...
    
    @abstractmethod
    async def get_monthly(self, user_id: int, year: int, month: int) -> Sequence[Payslip]:
        """Get all payslips for a specific month."""
        ...
    
    @abstractmethod
    async def get_by_period_employer(
        self,
        user_id: int,
        period_start: date,
        period_end: date,
        employer_name: str,
    ) -> Optional[Payslip]:
        """Get payslip for a specific period and employer."""
        ...
    
    @abstractmethod
    async def update(
        self,
        payslip_id: int,
        **kwargs,
    ) -> Optional[Payslip]:
        """Update a payslip record."""
        ...
    
    @abstractmethod
    async def delete(self, payslip_id: int) -> bool:
        """Delete a payslip record."""
        ...
    
    @abstractmethod
    async def get_total_net(self, user_id: int, start_date: date, end_date: date) -> int:
        """Get total net payment for a date range."""
        ...


class BillRepository(Protocol):
    """Protocol for Bill repository."""
    
    @abstractmethod
    async def add(
        self,
        user_id: int,
        name: str,
        provider: str,
        bill_type: str,
        amount: int,
        billing_cycle_start: date,
        billing_cycle_end: date,
        due_date: date,
        frequency: str = "monthly",
        currency: str = "COP",
        is_active: bool = True,
        payment_method: Optional[str] = None,
        auto_pay: bool = False,
        reminder_days_before: int = 3,
        gmail_message_id: Optional[str] = None,
        content_hash: Optional[str] = None,
        notes: Optional[str] = None,
    ) -> Bill:
        """Add a new bill record."""
        ...
    
    @abstractmethod
    async def get_by_id(self, bill_id: int) -> Optional[Bill]:
        """Get bill by ID."""
        ...
    
    @abstractmethod
    async def get_monthly(self, user_id: int, year: int, month: int) -> Sequence[Bill]:
        """Get all bills for a specific month."""
        ...
    
    @abstractmethod
    async def get_upcoming(self, user_id: int, days: int = 30) -> Sequence[Bill]:
        """Get upcoming bills within specified days."""
        ...
    
    @abstractmethod
    async def get_active(self, user_id: int) -> Sequence[Bill]:
        """Get all active bills for a user."""
        ...
    
    @abstractmethod
    async def update(
        self,
        bill_id: int,
        **kwargs,
    ) -> Optional[Bill]:
        """Update a bill record."""
        ...
    
    @abstractmethod
    async def delete(self, bill_id: int) -> bool:
        """Delete a bill record."""
        ...
    
    @abstractmethod
    async def get_total_due(self, user_id: int, start_date: date, end_date: date) -> int:
        """Get total amount due for a date range."""
        ...


class CashFlowRepository(Protocol):
    """Protocol for CashFlow repository."""
    
    @abstractmethod
    async def add(
        self,
        user_id: int,
        projection_date: date,
        flow_type: str,
        category: str,
        description: str,
        amount: int,
        running_balance: int,
        is_projected: bool = True,
        is_confirmed: bool = False,
        confirmed_at: Optional[datetime] = None,
        source_type: Optional[str] = None,
        source_id: Optional[int] = None,
        notes: Optional[str] = None,
    ) -> CashFlow:
        """Add a new cash flow record."""
        ...
    
    @abstractmethod
    async def get_by_id(self, cash_flow_id: int) -> Optional[CashFlow]:
        """Get cash flow by ID."""
        ...
    
    @abstractmethod
    async def get_monthly(self, user_id: int, year: int, month: int) -> Sequence[CashFlow]:
        """Get all cash flows for a specific month."""
        ...
    
    @abstractmethod
    async def get_by_date_range(
        self,
        user_id: int,
        start_date: date,
        end_date: date,
    ) -> Sequence[CashFlow]:
        """Get cash flows for a date range."""
        ...
    
    @abstractmethod
    async def get_by_source(self, source_type: str, source_id: int) -> Sequence[CashFlow]:
        """Get cash flows by source entity."""
        ...
    
    @abstractmethod
    async def update(
        self,
        cash_flow_id: int,
        **kwargs,
    ) -> Optional[CashFlow]:
        """Update a cash flow record."""
        ...
    
    @abstractmethod
    async def delete(self, cash_flow_id: int) -> bool:
        """Delete a cash flow record."""
        ...
    
    @abstractmethod
    async def get_latest_balance(self, user_id: int) -> int:
        """Get latest running balance for a user."""
        ...


class MonthCloseRepository(Protocol):
    """Protocol for MonthClose repository."""
    
    @abstractmethod
    async def add(
        self,
        user_id: int,
        period_start: date,
        period_end: date,
        total_income: int = 0,
        salary_income: int = 0,
        freelance_income: int = 0,
        investment_income: int = 0,
        other_income: int = 0,
        total_expenses: int = 0,
        fixed_expenses: int = 0,
        variable_expenses: int = 0,
        debt_payments: int = 0,
        investment_contributions: int = 0,
        net_savings: int = 0,
        savings_rate: Decimal = Decimal("0"),
        total_debt_balance: int = 0,
        debt_paid_this_month: int = 0,
        total_investment_value: int = 0,
        investment_returns: int = 0,
        net_worth: int = 0,
        net_worth_change: int = 0,
        is_closed: bool = False,
        closed_at: Optional[datetime] = None,
        notes: Optional[str] = None,
    ) -> MonthClose:
        """Add a new month close record."""
        ...
    
    @abstractmethod
    async def get_by_id(self, month_close_id: int) -> Optional[MonthClose]:
        """Get month close by ID."""
        ...
    
    @abstractmethod
    async def get_by_period(self, user_id: int, period_start: date) -> Optional[MonthClose]:
        """Get month close for a specific period."""
        ...
    
    @abstractmethod
    async def get_monthly(self, user_id: int, year: int, month: int) -> Optional[MonthClose]:
        """Get month close for a specific month."""
        ...
    
    @abstractmethod
    async def get_recent(self, user_id: int, limit: int = 12) -> Sequence[MonthClose]:
        """Get recent month closes."""
        ...
    
    @abstractmethod
    async def update(
        self,
        month_close_id: int,
        **kwargs,
    ) -> Optional[MonthClose]:
        """Update a month close record."""
        ...
    
    @abstractmethod
    async def delete(self, month_close_id: int) -> bool:
        """Delete a month close record."""
        ...
    
    @abstractmethod
    async def get_net_worth_history(self, user_id: int, months: int = 12) -> Sequence[MonthClose]:
        """Get net worth history for specified months."""
        ...
