"""
Importador del Excel existente (Contabilidad_2025.xlsx).
Migra ingresos, gastos, deudas e inversiones a DMoney DB.
"""
import pandas as pd
from datetime import date
from modules import income_manager, expense_manager, debt_manager, investment_manager

MONTH_MAP = {
    "ene": 1, "feb": 2, "mar": 3, "abr": 4, "may": 5, "jun": 6,
    "jul": 7, "ago": 8, "sep": 9, "oct": 10, "nov": 11, "dic": 12,
    "enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5, "junio": 6,
    "julio": 7, "agosto": 8, "septiembre": 9, "octubre": 10, "noviembre": 11, "diciembre": 12,
}


def import_from_excel(filepath: str, year: int = 2025) -> dict:
    xl = pd.ExcelFile(filepath)
    results = {"incomes": 0, "expenses": 0, "debts": 0, "investments": 0}

    # --- Ingresos ---
    df_inc = pd.read_excel(filepath, sheet_name="Ingresos", header=0, index_col=0)
    for category, row in df_inc.iterrows():
        if pd.isna(category) or category == "Total":
            continue
        for col in df_inc.columns:
            val = row[col]
            if pd.isna(val) or val == 0:
                continue
            col_str = str(col).lower().replace("-", " ").strip()
            for key, month_num in MONTH_MAP.items():
                if key in col_str:
                    y = year
                    if "26" in col_str:
                        y = 2026
                    try:
                        income_manager.add_income(
                            str(category).strip(), float(val),
                            entry_date=date(y, month_num, 1)
                        )
                        results["incomes"] += 1
                    except Exception:
                        pass
                    break

    # --- Gastos ---
    df_exp = pd.read_excel(filepath, sheet_name="Gastos", header=0, index_col=0)
    months_gastos = [
        (1, "Enero"), (2, "Febrero"), (3, "Marzo"), (4, "Abril"),
        (5, "Mayo"), (6, "Junio"), (7, "Julio"), (8, "Agosto"),
        (9, "Septiembre"),
    ]
    for category, row in df_exp.iterrows():
        if pd.isna(category) or category == "Total":
            continue
        for month_num, col_name in months_gastos:
            try:
                val = row[col_name]
            except KeyError:
                continue
            if pd.isna(val) or val == 0:
                continue
            try:
                expense_manager.add_expense(
                    str(category).strip(), float(val),
                    entry_date=date(year, month_num, 1)
                )
                results["expenses"] += 1
            except Exception:
                pass

    # --- Deudas ---
    df_deb = pd.read_excel(filepath, sheet_name="Deudas", header=0)
    df_deb.columns = ["name", "balance", "month", "saldo", "ea", "mv", "cuotas", "interests", "start", "cur_int"]
    for _, row in df_deb.iterrows():
        if pd.isna(row["name"]) or row["name"] == "Deuda" or row["name"] == "Total":
            continue
        try:
            debt_type = "Tarjeta de crédito" if "Tarjeta" in str(row["name"]) else "Crédito libre inversión"
            monthly = float(row["balance"]) * float(row["mv"]) * 1.3 if not pd.isna(row["mv"]) else 0
            debt_manager.add_debt(
                name=str(row["name"]).strip(),
                debt_type=debt_type,
                original_amount=float(row["balance"]),
                current_balance=float(row["balance"]),
                interest_rate_ea=float(row["ea"]),
                total_installments=int(row["cuotas"]) if not pd.isna(row["cuotas"]) else 12,
                monthly_payment=monthly,
                bank="Colpatria" if "Colpatria" in str(row["name"]) else "BBVA",
            )
            results["debts"] += 1
        except Exception:
            pass

    # --- Inversiones ---
    df_inv = pd.read_excel(filepath, sheet_name="Inversiones", header=0)
    df_inv.columns = [
        "name", "capital", "ent_int", "ea", "mv", "daily", "start", "end",
        "int_month", "days", "months", "final", "int_today", "vf", "d2", "pct", "int2", "yr_dup", "mo_dup"
    ]
    for _, row in df_inv.iterrows():
        if pd.isna(row["name"]) or row["name"] in ("Inversion", "Total") or pd.isna(row["capital"]) or row["capital"] == 0:
            continue
        try:
            ea = float(row["ea"]) if not pd.isna(row["ea"]) else 0
            if ea == 0:
                continue
            platform_map = {"Bolsillo Lulo": "Lulo Bank", "Bolsillo NU": "NU Bank",
                            "Ahorro Trii": "Trii", "Ualá": "Ualá"}
            platform = platform_map.get(str(row["name"]).strip(), str(row["name"]).strip())
            start = row["start"].date() if not pd.isna(row["start"]) else date.today()
            end = row["end"].date() if not pd.isna(row["end"]) else None
            investment_manager.add_investment(
                platform=platform,
                name=str(row["name"]).strip(),
                capital=float(row["capital"]),
                interest_type="EA",
                interest_rate=ea,
                start_date=start,
                end_date=end,
            )
            results["investments"] += 1
        except Exception:
            pass

    return results
