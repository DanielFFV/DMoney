"""Tests for SQLAlchemy models - verifying money as integer (COP)."""

from app.models.income import Income
from app.models.expense import Expense
from app.models.debt import Debt
from app.models.investment import Investment
from app.models.budget import Budget
from app.models.payslip import Payslip
from app.models.bill import Bill
from app.models.cash_flow import CashFlow
from app.models.month_close import MonthClose
from app.models.user import User
from app.models.email_log import EmailIngestionLog
from app.models.constants import AnnualConstants


def test_income_model_has_integer_amount():
    """Income.amount should be Integer (COP as integer)."""
    assert Income.amount.type.python_type == int  # COP as integer


def test_expense_model_has_integer_amount():
    """Expense.amount should be Integer (COP as integer)."""
    assert Expense.amount.type.python_type == int


def test_debt_model_has_integer_amounts():
    """Debt amounts should be Integer (COP as integer)."""
    assert Debt.original_amount.type.python_type == int
    assert Debt.current_balance.type.python_type == int
    assert Debt.monthly_fee.type.python_type == int
    assert Debt.insurance_fee.type.python_type == int
    assert Debt.installment_amount.type.python_type == int
    assert Debt.minimum_payment.type.python_type == int


def test_investment_model_has_integer_amounts():
    """Investment amounts should be Integer (COP as integer)."""
    assert Investment.invested_amount.type.python_type == int
    assert Investment.current_value.type.python_type == int
    assert Investment.total_returns.type.python_type == int


def test_budget_model_has_integer_amounts():
    """Budget amounts should be Integer (COP as integer)."""
    assert Budget.allocated_amount.type.python_type == int
    assert Budget.spent_amount.type.python_type == int


def test_payslip_model_has_integer_amounts():
    """Payslip amounts should be Integer (COP as integer)."""
    assert Payslip.basic_salary.type.python_type == int
    assert Payslip.transport_allowance.type.python_type == int
    assert Payslip.total_earnings.type.python_type == int
    assert Payslip.total_deductions.type.python_type == int
    assert Payslip.net_payment.type.python_type == int
    assert Payslip.smmlv_value.type.python_type == int
    assert Payslip.aux_transporte_value.type.python_type == int
    assert Payslip.uvt_value.type.python_type == int


def test_bill_model_has_integer_amount():
    """Bill.amount should be Integer (COP as integer)."""
    assert Bill.amount.type.python_type == int
    assert Bill.paid_amount.type.python_type == int


def test_cash_flow_model_has_integer_amount():
    """CashFlow.amount should be Integer (COP as integer)."""
    assert CashFlow.amount.type.python_type == int
    assert CashFlow.running_balance.type.python_type == int


def test_month_close_model_has_integer_amounts():
    """MonthClose amounts should be Integer (COP as integer)."""
    assert MonthClose.total_income.type.python_type == int
    assert MonthClose.total_expenses.type.python_type == int
    assert MonthClose.net_savings.type.python_type == int
    assert MonthClose.total_debt_balance.type.python_type == int
    assert MonthClose.total_investment_value.type.python_type == int
    assert MonthClose.net_worth.type.python_type == int


def test_constants_model_has_integer_amounts():
    """AnnualConstants amounts should be Integer (COP as integer)."""
    assert AnnualConstants.smmlv.type.python_type == int
    assert AnnualConstants.aux_transporte.type.python_type == int
    assert AnnualConstants.uvt.type.python_type == int
    assert AnnualConstants.davibank_fee.type.python_type == int
    assert AnnualConstants.davibank_insurance.type.python_type == int


def test_rate_columns_are_numeric():
    """Rate columns should be Numeric (not float)."""
    # Debt rates
    assert str(Debt.ea_rate.type) == "NUMERIC(10, 6)"
    assert str(Debt.mv_rate.type) == "NUMERIC(10, 6)"
    assert str(Debt.daily_rate.type) == "NUMERIC(10, 6)"
    # Investment returns
    assert str(Investment.ea_return.type) == "NUMERIC(10, 6)"
    assert str(Investment.mv_return.type) == "NUMERIC(10, 6)"
    # Constants rates
    assert str(AnnualConstants.davibank_mv_rate.type) == "NUMERIC(10, 6)"
    assert str(AnnualConstants.davibank_ea_rate.type) == "NUMERIC(10, 6)"
    # Income/Expense exchange rates
    assert str(Income.exchange_rate.type) == "NUMERIC(10, 6)"
    assert str(Expense.exchange_rate.type) == "NUMERIC(10, 6)"
    # MonthClose savings rate
    assert str(MonthClose.savings_rate.type) == "NUMERIC(5, 2)"
