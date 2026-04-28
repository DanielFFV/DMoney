from datetime import date
from core.database import get_conn
from utils.financial_calc import ea_to_mv, ea_to_daily, daily_interest, monthly_interest, years_to_double


def add_investment(platform: str, name: str, capital: float, interest_type: str,
                   interest_rate: float, start_date: date = None, end_date: date = None) -> int:
    mv = ea_to_mv(interest_rate) if interest_type == "EA" else (interest_rate if interest_type == "MV" else 0)
    daily = ea_to_daily(interest_rate) if interest_type == "EA" else 0
    ea = interest_rate if interest_type == "EA" else 0

    with get_conn() as conn:
        cur = conn.execute(
            """INSERT INTO investments
               (platform, name, capital, interest_type, interest_rate,
                interest_rate_mv, interest_rate_daily, start_date, end_date)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (platform, name, capital, interest_type, interest_rate,
             mv, daily, str(start_date) if start_date else None,
             str(end_date) if end_date else None),
        )
        return cur.lastrowid


def get_active_investments() -> list:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM investments WHERE active=1 ORDER BY capital DESC"
        ).fetchall()
        return [dict(r) for r in rows]


def get_total_invested() -> float:
    with get_conn() as conn:
        row = conn.execute(
            "SELECT COALESCE(SUM(capital), 0) as total FROM investments WHERE active=1"
        ).fetchone()
        return row["total"]


def get_monthly_yield() -> float:
    """Rendimiento mensual estimado del portafolio completo."""
    investments = get_active_investments()
    total = 0.0
    for inv in investments:
        if inv["interest_rate_mv"]:
            total += inv["capital"] * inv["interest_rate_mv"]
        elif inv["interest_rate"]:
            mv = ea_to_mv(inv["interest_rate"])
            total += inv["capital"] * mv
    return total


def get_investment_detail(inv_id: int) -> dict:
    with get_conn() as conn:
        inv = dict(conn.execute("SELECT * FROM investments WHERE id=?", (inv_id,)).fetchone())
    ea = inv["interest_rate"] if inv["interest_type"] == "EA" else ea_to_mv(inv["interest_rate"])
    inv["monthly_yield"] = monthly_interest(inv["capital"], ea if inv["interest_type"] == "EA" else 0)
    inv["years_to_double"] = years_to_double(ea) if inv["interest_type"] == "EA" else 0
    return inv


def update_capital(inv_id: int, new_capital: float):
    with get_conn() as conn:
        conn.execute("UPDATE investments SET capital=? WHERE id=?", (new_capital, inv_id))


def update_interest_rate(inv_id: int, new_interest_rate: float):
    with get_conn() as conn:
        conn.execute("UPDATE investments SET interest_rate=? WHERE id=?", (new_interest_rate, inv_id))


def deactivate_investment(inv_id: int):
    with get_conn() as conn:
        conn.execute("UPDATE investments SET active=0 WHERE id=?", (inv_id,))
