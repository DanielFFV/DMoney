import sqlite3
from contextlib import contextmanager
from config.settings import DB_PATH


def init_db():
    with get_conn() as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS incomes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                category TEXT NOT NULL,
                amount REAL NOT NULL,
                description TEXT,
                date TEXT NOT NULL,
                month INTEGER NOT NULL,
                year INTEGER NOT NULL,
                created_at TEXT DEFAULT (datetime('now'))
            );

            CREATE TABLE IF NOT EXISTS expenses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                category TEXT NOT NULL,
                amount REAL NOT NULL,
                description TEXT,
                date TEXT NOT NULL,
                month INTEGER NOT NULL,
                year INTEGER NOT NULL,
                is_recurring INTEGER DEFAULT 0,
                created_at TEXT DEFAULT (datetime('now'))
            );

            CREATE TABLE IF NOT EXISTS debts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                debt_type TEXT NOT NULL,
                original_amount REAL NOT NULL,
                current_balance REAL NOT NULL,
                interest_rate_ea REAL NOT NULL,
                interest_rate_mv REAL,
                total_installments INTEGER,
                paid_installments INTEGER DEFAULT 0,
                monthly_payment REAL,
                start_date TEXT,
                bank TEXT,
                active INTEGER DEFAULT 1,
                created_at TEXT DEFAULT (datetime('now'))
            );

            CREATE TABLE IF NOT EXISTS investments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                platform TEXT NOT NULL,
                name TEXT NOT NULL,
                capital REAL NOT NULL,
                interest_type TEXT NOT NULL,
                interest_rate REAL NOT NULL,
                interest_rate_mv REAL,
                interest_rate_daily REAL,
                start_date TEXT,
                end_date TEXT,
                active INTEGER DEFAULT 1,
                created_at TEXT DEFAULT (datetime('now'))
            );

            CREATE TABLE IF NOT EXISTS payment_plans (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                debt_id INTEGER NOT NULL,
                installment_number INTEGER NOT NULL,
                payment_date TEXT,
                total_payment REAL NOT NULL,
                interest_portion REAL NOT NULL,
                capital_portion REAL NOT NULL,
                remaining_balance REAL NOT NULL,
                paid INTEGER DEFAULT 0,
                FOREIGN KEY (debt_id) REFERENCES debts(id)
            );
        """)


@contextmanager
def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
