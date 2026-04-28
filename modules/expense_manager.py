from datetime import date
from core.database import get_conn


def add_expense(category: str, amount: float, description: str = "",
                entry_date: date = None, is_recurring: bool = False) -> int:
    entry_date = entry_date or date.today()
    with get_conn() as conn:
        cur = conn.execute(
            """INSERT INTO expenses (category, amount, description, date, month, year, is_recurring)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (category, amount, description, str(entry_date),
             entry_date.month, entry_date.year, int(is_recurring)),
        )
        return cur.lastrowid


def get_monthly_expenses(month: int, year: int) -> list:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM expenses WHERE month=? AND year=? ORDER BY category, date",
            (month, year),
        ).fetchall()
        return [dict(r) for r in rows]


def get_monthly_total(month: int, year: int) -> float:
    with get_conn() as conn:
        row = conn.execute(
            "SELECT COALESCE(SUM(amount), 0) as total FROM expenses WHERE month=? AND year=?",
            (month, year),
        ).fetchone()
        return row["total"]


def get_expense_by_category(month: int, year: int) -> dict:
    with get_conn() as conn:
        rows = conn.execute(
            """SELECT category, SUM(amount) as total
               FROM expenses WHERE month=? AND year=?
               GROUP BY category ORDER BY total DESC""",
            (month, year),
        ).fetchall()
        return {r["category"]: r["total"] for r in rows}


def delete_expense(expense_id: int):
    with get_conn() as conn:
        conn.execute("DELETE FROM expenses WHERE id=?", (expense_id,))


def get_recurring_expenses() -> list:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT DISTINCT category, AVG(amount) as avg_amount FROM expenses WHERE is_recurring=1 GROUP BY category"
        ).fetchall()
        return [dict(r) for r in rows]
