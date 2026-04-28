from datetime import date
from core.database import get_conn
from utils.financial_calc import ea_to_mv, amortization_table, total_interest_cost, debt_free_date


def add_debt(name: str, debt_type: str, original_amount: float, current_balance: float,
             interest_rate_ea: float, total_installments: int, monthly_payment: float,
             start_date: date = None, bank: str = "") -> int:
    mv = ea_to_mv(interest_rate_ea)
    start_date = start_date or date.today()
    with get_conn() as conn:
        cur = conn.execute(
            """INSERT INTO debts
               (name, debt_type, original_amount, current_balance, interest_rate_ea,
                interest_rate_mv, total_installments, monthly_payment, start_date, bank)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (name, debt_type, original_amount, current_balance, interest_rate_ea,
             mv, total_installments, monthly_payment, str(start_date), bank),
        )
        debt_id = cur.lastrowid
        _generate_payment_plan(conn, debt_id, current_balance, mv, monthly_payment, start_date)
        return debt_id


def _generate_payment_plan(conn, debt_id: int, balance: float, mv: float,
                            monthly_payment: float, start_date: date):
    from dateutil.relativedelta import relativedelta
    conn.execute("DELETE FROM payment_plans WHERE debt_id=?", (debt_id,))
    rows = amortization_table(balance, mv, monthly_payment)
    for i, row in enumerate(rows):
        payment_date = start_date + relativedelta(months=i + 1)
        conn.execute(
            """INSERT INTO payment_plans
               (debt_id, installment_number, payment_date, total_payment,
                interest_portion, capital_portion, remaining_balance)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (debt_id, row["period"], str(payment_date), row["payment"],
             row["interest"], row["capital"], row["balance"]),
        )


def get_active_debts() -> list:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM debts WHERE active=1 ORDER BY current_balance DESC"
        ).fetchall()
        return [dict(r) for r in rows]


def get_total_debt() -> float:
    with get_conn() as conn:
        row = conn.execute(
            "SELECT COALESCE(SUM(current_balance), 0) as total FROM debts WHERE active=1"
        ).fetchone()
        return row["total"]


def get_monthly_debt_payments() -> float:
    with get_conn() as conn:
        row = conn.execute(
            "SELECT COALESCE(SUM(monthly_payment), 0) as total FROM debts WHERE active=1"
        ).fetchone()
        return row["total"]


def get_payment_plan(debt_id: int) -> list:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM payment_plans WHERE debt_id=? ORDER BY installment_number",
            (debt_id,),
        ).fetchall()
        return [dict(r) for r in rows]


def get_debt_summary(debt_id: int) -> dict:
    plan = get_payment_plan(debt_id)
    with get_conn() as conn:
        debt = dict(conn.execute("SELECT * FROM debts WHERE id=?", (debt_id,)).fetchone())
    debt["total_interest"] = total_interest_cost(plan)
    debt["remaining_installments"] = len([p for p in plan if not p["paid"]])
    return debt


def mark_installment_paid(debt_id: int, installment_number: int, new_balance: float):
    with get_conn() as conn:
        conn.execute(
            "UPDATE payment_plans SET paid=1 WHERE debt_id=? AND installment_number=?",
            (debt_id, installment_number),
        )
        conn.execute(
            "UPDATE debts SET current_balance=?, paid_installments=paid_installments+1 WHERE id=?",
            (new_balance, debt_id),
        )


def deactivate_debt(debt_id: int):
    with get_conn() as conn:
        conn.execute("UPDATE debts SET active=0, current_balance=0 WHERE id=?", (debt_id,))
