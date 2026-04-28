from datetime import date
from modules import income_manager, expense_manager, debt_manager, investment_manager
from utils.financial_calc import monthly_budget_balance


def get_monthly_summary(month: int, year: int) -> dict:
    income = income_manager.get_monthly_total(month, year)
    expenses = expense_manager.get_monthly_total(month, year)
    debt_payments = debt_manager.get_monthly_debt_payments()
    monthly_yield = investment_manager.get_monthly_yield()

    balance = monthly_budget_balance(income, expenses, debt_payments)
    balance["monthly_yield"] = round(monthly_yield, 0)
    balance["effective_income"] = round(income + monthly_yield, 0)
    balance["total_debt"] = debt_manager.get_total_debt()
    balance["total_invested"] = investment_manager.get_total_invested()
    balance["net_worth"] = round(balance["total_invested"] - balance["total_debt"], 0)

    balance["income_by_category"] = income_manager.get_income_by_category(month, year)
    balance["expenses_by_category"] = expense_manager.get_expense_by_category(month, year)
    balance["active_debts"] = debt_manager.get_active_debts()
    balance["active_investments"] = investment_manager.get_active_investments()
    balance["month"] = month
    balance["year"] = year
    return balance


def get_annual_summary(year: int) -> list[dict]:
    return [get_monthly_summary(m, year) for m in range(1, 13)]


def get_financial_health_score(summary: dict) -> tuple[int, str]:
    """Puntaje de salud financiera 0-100 con descripción."""
    score = 50
    if summary["income"] > 0:
        if summary["savings_rate"] >= 20:
            score += 20
        elif summary["savings_rate"] >= 10:
            score += 10
        elif summary["savings_rate"] < 0:
            score -= 20

    debt_to_income = (summary["debt_payments"] / summary["income"] * 100) if summary["income"] else 100
    if debt_to_income < 30:
        score += 15
    elif debt_to_income > 50:
        score -= 15

    if summary["total_invested"] > 0:
        score += 10
    if summary["net_worth"] > 0:
        score += 5

    score = max(0, min(100, score))
    if score >= 80:
        label = "Excelente"
    elif score >= 60:
        label = "Buena"
    elif score >= 40:
        label = "Regular"
    else:
        label = "Crítica"

    return score, label
