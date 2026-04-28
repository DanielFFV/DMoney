from datetime import date
from core.database import get_conn


def add_income(category: str, amount: float, description: str = "", entry_date: date = None) -> int:
    entry_date = entry_date or date.today()
    with get_conn() as conn:
        cur = conn.execute(
            """INSERT INTO incomes (category, amount, description, date, month, year)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (category, amount, description, str(entry_date), entry_date.month, entry_date.year),
        )
        return cur.lastrowid


def get_monthly_incomes(month: int, year: int) -> list:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM incomes WHERE month=? AND year=? ORDER BY date",
            (month, year),
        ).fetchall()
        return [dict(r) for r in rows]


def get_monthly_total(month: int, year: int) -> float:
    with get_conn() as conn:
        row = conn.execute(
            "SELECT COALESCE(SUM(amount), 0) as total FROM incomes WHERE month=? AND year=?",
            (month, year),
        ).fetchone()
        return row["total"]


def delete_income(income_id: int):
    with get_conn() as conn:
        conn.execute("DELETE FROM incomes WHERE id=?", (income_id,))


def get_income_by_category(month: int, year: int) -> dict:
    with get_conn() as conn:
        rows = conn.execute(
            """SELECT category, SUM(amount) as total
               FROM incomes WHERE month=? AND year=?
               GROUP BY category ORDER BY total DESC""",
            (month, year),
        ).fetchall()
        return {r["category"]: r["total"] for r in rows}
