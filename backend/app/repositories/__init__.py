"""
FinControl Repository layer.

Defines Protocol interfaces (app.repositories.protocols) and SQLAlchemy
2.0 implementations (app.repositories.sql_*_repo) for all domain aggregates.
"""

from app.repositories.protocols import (
    Bill,
    BillRepository,
    Budget,
    BudgetRepository,
    CashFlow,
    CashFlowRepository,
    Debt,
    DebtRepository,
    Expense,
    ExpenseRepository,
    Income,
    IncomeRepository,
    Investment,
    InvestmentRepository,
    MonthClose,
    MonthCloseRepository,
    Payslip,
    PayslipRepository,
)

__all__ = [
    "Bill",
    "BillRepository",
    "Budget",
    "BudgetRepository",
    "CashFlow",
    "CashFlowRepository",
    "Debt",
    "DebtRepository",
    "Expense",
    "ExpenseRepository",
    "Income",
    "IncomeRepository",
    "Investment",
    "InvestmentRepository",
    "MonthClose",
    "MonthCloseRepository",
    "Payslip",
    "PayslipRepository",
]
