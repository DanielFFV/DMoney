#!/usr/bin/env python3
"""
DMoney — Gestión financiera personal
Punto de entrada principal. Ejecutar con: python main.py
"""
import sys
from datetime import date
from rich.console import Console
from rich.prompt import Prompt, Confirm, FloatPrompt, IntPrompt
from rich import print as rprint

from core.database import init_db
from ui.dashboard import (
    render_header, render_monthly_summary, render_debts_table,
    render_investments_table, render_expense_breakdown, console
)
from ui.formatters import month_name, cop, pct
from modules import income_manager, expense_manager, debt_manager, investment_manager
from modules.summary_engine import get_monthly_summary
from config.settings import (
    INCOME_CATEGORIES, EXPENSE_CATEGORIES, DEBT_TYPES,
    INVESTMENT_PLATFORMS, INTEREST_TYPES
)


def pick(options: list, prompt: str = "Elige") -> str:
    for i, opt in enumerate(options, 1):
        rprint(f"  [dim]{i}.[/dim] {opt}")
    while True:
        choice = IntPrompt.ask(prompt, default=1)
        if 1 <= choice <= len(options):
            return options[choice - 1]
        rprint("[red]Opción inválida[/red]")


def current_month_year() -> tuple[int, int]:
    today = date.today()
    return today.month, today.year


# ── Ingresos ────────────────────────────────────────────────────────────────

def menu_ingresos():
    while True:
        console.rule("[green]Ingresos[/green]")
        rprint(" 1. Registrar ingreso")
        rprint(" 2. Ver ingresos del mes")
        rprint(" 3. Volver")
        choice = Prompt.ask("Opción", choices=["1", "2", "3"])

        if choice == "1":
            rprint("\n[bold]Categoría:[/bold]")
            cat = pick(INCOME_CATEGORIES)
            amount = FloatPrompt.ask("Monto (COP)")
            desc = Prompt.ask("Descripción (opcional)", default="")
            day = IntPrompt.ask("Día del mes", default=date.today().day)
            m, y = current_month_year()
            income_manager.add_income(cat, amount, desc, date(y, m, day))
            rprint(f"[green]✓ Ingreso registrado:[/green] {cat} — {cop(amount)}")

        elif choice == "2":
            m, y = current_month_year()
            incomes = income_manager.get_monthly_incomes(m, y)
            total = income_manager.get_monthly_total(m, y)
            console.rule(f"{month_name(m)} {y}")
            for inc in incomes:
                rprint(f"  [dim]{inc['date']}[/dim]  {inc['category']:20s}  [green]{cop(inc['amount'])}[/green]  {inc['description']}")
            rprint(f"\n  [bold]Total: [green]{cop(total)}[/green][/bold]")
        else:
            break


# ── Gastos ──────────────────────────────────────────────────────────────────

def menu_gastos():
    while True:
        console.rule("[red]Gastos[/red]")
        rprint(" 1. Registrar gasto")
        rprint(" 2. Ver gastos del mes")
        rprint(" 3. Ver por categoría")
        rprint(" 4. Volver")
        choice = Prompt.ask("Opción", choices=["1", "2", "3", "4"])

        if choice == "1":
            rprint("\n[bold]Categoría:[/bold]")
            cat = pick(EXPENSE_CATEGORIES)
            amount = FloatPrompt.ask("Monto (COP)")
            desc = Prompt.ask("Descripción (opcional)", default="")
            recurring = Confirm.ask("¿Es gasto recurrente mensual?", default=False)
            m, y = current_month_year()
            expense_manager.add_expense(cat, amount, desc, date(y, m, date.today().day), recurring)
            rprint(f"[green]✓ Gasto registrado:[/green] {cat} — {cop(amount)}")

        elif choice == "2":
            m, y = current_month_year()
            expenses = expense_manager.get_monthly_expenses(m, y)
            total = expense_manager.get_monthly_total(m, y)
            for exp in expenses:
                rprint(f"  [dim]{exp['date']}[/dim]  {exp['category']:25s}  [red]{cop(exp['amount'])}[/red]  {exp['description']}")
            rprint(f"\n  [bold]Total: [red]{cop(total)}[/red][/bold]")

        elif choice == "3":
            m, y = current_month_year()
            by_cat = expense_manager.get_expense_by_category(m, y)
            render_expense_breakdown(by_cat)
        else:
            break


# ── Deudas ──────────────────────────────────────────────────────────────────

def menu_deudas():
    while True:
        console.rule("[yellow]Deudas[/yellow]")
        rprint(" 1. Registrar deuda / tarjeta")
        rprint(" 2. Ver deudas activas")
        rprint(" 3. Ver plan de pagos")
        rprint(" 4. Volver")
        choice = Prompt.ask("Opción", choices=["1", "2", "3", "4"])

        if choice == "1":
            name = Prompt.ask("Nombre (ej: Tarjeta Colpatria)")
            rprint("\n[bold]Tipo:[/bold]")
            dtype = pick(DEBT_TYPES)
            balance = FloatPrompt.ask("Saldo actual (COP)")
            ea = FloatPrompt.ask("Tasa EA (ej: 0.2569 para 25.69%)")
            installments = IntPrompt.ask("Número de cuotas restantes")
            monthly = FloatPrompt.ask("Cuota mensual (COP)")
            bank = Prompt.ask("Banco/entidad", default="")
            debt_manager.add_debt(name, dtype, balance, balance, ea, installments, monthly, bank=bank)
            rprint(f"[green]✓ Deuda registrada:[/green] {name} — Saldo {cop(balance)}")

        elif choice == "2":
            debts = debt_manager.get_active_debts()
            if debts:
                render_debts_table(debts)
            else:
                rprint("[dim]Sin deudas activas registradas.[/dim]")

        elif choice == "3":
            debts = debt_manager.get_active_debts()
            if not debts:
                rprint("[dim]Sin deudas activas.[/dim]")
                continue
            for i, d in enumerate(debts, 1):
                rprint(f"  {i}. {d['name']}")
            idx = IntPrompt.ask("¿Qué deuda ver?", default=1)
            if 1 <= idx <= len(debts):
                debt_id = debts[idx - 1]["id"]
                plan = debt_manager.get_payment_plan(debt_id)
                from rich.table import Table
                from rich import box
                t = Table(box=box.SIMPLE)
                t.add_column("Cuota", justify="right")
                t.add_column("Fecha")
                t.add_column("Pago total", justify="right", style="yellow")
                t.add_column("Intereses", justify="right", style="red")
                t.add_column("Capital", justify="right", style="green")
                t.add_column("Saldo", justify="right")
                t.add_column("Pagada")
                for p in plan[:24]:
                    t.add_row(
                        str(p["installment_number"]),
                        str(p["payment_date"]),
                        cop(p["total_payment"]),
                        cop(p["interest_portion"]),
                        cop(p["capital_portion"]),
                        cop(p["remaining_balance"]),
                        "✓" if p["paid"] else "○",
                    )
                console.print(t)
        else:
            break


# ── Inversiones ─────────────────────────────────────────────────────────────

def menu_inversiones():
    while True:
        console.rule("[cyan]Inversiones[/cyan]")
        rprint(" 1. Registrar inversión / bolsillo")
        rprint(" 2. Ver inversiones activas")
        rprint(" 3. Actualizar capital")
        rprint(" 4. Actualizar tasa de interes EA")
        rprint(" 5. Volver")
        choice = Prompt.ask("Opción", choices=["1", "2", "3", "4","5"])

        if choice == "1":
            rprint("\n[bold]Plataforma:[/bold]")
            platform = pick(INVESTMENT_PLATFORMS)
            name = Prompt.ask("Nombre del bolsillo/inversión")
            capital = FloatPrompt.ask("Capital inicial (COP)")
            rprint("\n[bold]Tipo de tasa:[/bold]")
            rate_type = pick(INTEREST_TYPES)
            rate = FloatPrompt.ask(f"Tasa {rate_type} (ej: 0.095 para 9.5%)")
            investment_manager.add_investment(platform, name, capital, rate_type, rate)
            rprint(f"[green]✓ Inversión registrada:[/green] {name} @ {cop(capital)}")

        elif choice == "2":
            investments = investment_manager.get_active_investments()
            if investments:
                render_investments_table(investments)
                monthly = investment_manager.get_monthly_yield()
                rprint(f"\n  [bold]Rendimiento mensual estimado: [cyan]{cop(monthly)}[/cyan][/bold]")
            else:
                rprint("[dim]Sin inversiones registradas.[/dim]")

        elif choice == "3":
            investments = investment_manager.get_active_investments()
            if not investments:
                rprint("[dim]Sin inversiones activas.[/dim]")
                continue
            for i, inv in enumerate(investments, 1):
                rprint(f"  {i}. {inv['platform']} — {inv['name']} ({cop(inv['capital'])})")
            idx = IntPrompt.ask("¿Cuál actualizar?", default=1)
            if 1 <= idx <= len(investments):
                new_cap = FloatPrompt.ask("Nuevo capital (COP)")
                investment_manager.update_capital(investments[idx - 1]["id"], new_cap)
                rprint("[green]✓ Capital actualizado[/green]")

        elif choice == "4":
            investments = investment_manager.get_active_investments()
            if not investments:
                rprint("[dim]Sin inversiones activas.[/dim]")
                continue
            for i, inv in enumerate(investments, 1):
                rprint(f"  {i}. {inv['platform']} — {inv['name']} ({pct(inv['interest_rate'])})")
            idx = IntPrompt.ask("¿Cuál actualizar?", default=1)
            if 1 <= idx <= len(investments):
                new_interest = FloatPrompt.ask(f"Nueva tasa de interés (ej: 0.095 para 9.5%)")
                investment_manager.update_interest_rate(investments[idx - 1]["id"], new_interest/100)
                rprint("[green]✓ Interés ES actualizado[/green]")

        else:
            break


# ── Resumen ──────────────────────────────────────────────────────────────────

def menu_resumen():
    m, y = current_month_year()
    summary = get_monthly_summary(m, y)
    render_monthly_summary(summary)
    if summary["active_debts"]:
        render_debts_table(summary["active_debts"])
    if summary["active_investments"]:
        render_investments_table(summary["active_investments"])
    if summary["expenses_by_category"]:
        render_expense_breakdown(summary["expenses_by_category"])


# ── Importar Excel ───────────────────────────────────────────────────────────

def menu_importar():
    filepath = Prompt.ask("Ruta del archivo Excel", default="Contabilidad_2025.xlsx")
    from utils.excel_importer import import_from_excel
    rprint("[yellow]Importando datos...[/yellow]")
    try:
        results = import_from_excel(filepath)
        rprint(f"[green]✓ Importación completa:[/green]")
        for k, v in results.items():
            rprint(f"  {k}: {v} registros")
    except FileNotFoundError:
        rprint(f"[red]Archivo no encontrado:[/red] {filepath}")
    except Exception as e:
        rprint(f"[red]Error:[/red] {e}")


# ── Main ─────────────────────────────────────────────────────────────────────

def main():
    init_db()
    render_header()

    MENU = {
        "1": ("📊  Resumen financiero", menu_resumen),
        "2": ("💰  Ingresos", menu_ingresos),
        "3": ("💸  Gastos", menu_gastos),
        "4": ("🏦  Deudas y tarjetas", menu_deudas),
        "5": ("📈  Inversiones y bolsillos", menu_inversiones),
        "6": ("📂  Importar desde Excel", menu_importar),
        "7": ("❌  Salir", None),
    }

    while True:
        console.rule()
        for key, (label, _) in MENU.items():
            rprint(f"  [bold]{key}.[/bold] {label}")
        choice = Prompt.ask("\nOpción", choices=list(MENU.keys()))
        label, fn = MENU[choice]
        if fn is None:
            rprint("[dim]Hasta luego.[/dim]")
            sys.exit(0)
        fn()


if __name__ == "__main__":
    main()
