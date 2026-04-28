from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.columns import Columns
from rich.text import Text
from rich import box
from ui.formatters import cop, pct, month_name, delta_color
from modules.summary_engine import get_financial_health_score

console = Console()


def render_header():
    console.print(Panel(
        "[bold purple]DMoney[/bold purple]  [dim]v1.0.0 — Gestión financiera personal[/dim]",
        border_style="purple", padding=(0, 2)
    ))


def render_monthly_summary(summary: dict):
    month_label = f"{month_name(summary['month'])} {summary['year']}"
    score, label = get_financial_health_score(summary)
    score_color = {"Excelente": "green", "Buena": "cyan", "Regular": "yellow", "Crítica": "red"}[label]

    cards = [
        Panel(f"[bold]{cop(summary['income'])}[/bold]\n[dim]Ingresos del mes[/dim]",
              border_style="green", padding=(0, 1)),
        Panel(f"[bold]{cop(summary['expenses'])}[/bold]\n[dim]Gastos del mes[/dim]",
              border_style="red", padding=(0, 1)),
        Panel(f"[bold {delta_color(summary['free_cash'])}]{cop(summary['free_cash'])}[/bold {delta_color(summary['free_cash'])}]\n[dim]Flujo libre[/dim]",
              border_style=delta_color(summary["free_cash"]), padding=(0, 1)),
        Panel(f"[bold cyan]{cop(summary['monthly_yield'])}[/bold cyan]\n[dim]Rendimiento inversiones[/dim]",
              border_style="cyan", padding=(0, 1)),
        Panel(f"[bold {score_color}]{score}/100 — {label}[/bold {score_color}]\n[dim]Salud financiera[/dim]",
              border_style=score_color, padding=(0, 1)),
    ]
    console.rule(f"[bold]{month_label}[/bold]")
    console.print(Columns(cards, equal=True, expand=True))


def render_debts_table(debts: list):
    t = Table(title="Deudas activas", box=box.SIMPLE_HEAVY, show_footer=True)
    t.add_column("Nombre", style="white")
    t.add_column("Tipo", style="dim")
    t.add_column("Saldo", justify="right", style="red", footer=f"[bold]{cop(sum(d['current_balance'] for d in debts))}[/bold]")
    t.add_column("Cuota mensual", justify="right", style="yellow", footer=f"[bold]{cop(sum(d['monthly_payment'] for d in debts))}[/bold]")
    t.add_column("Tasa EA", justify="right", style="dim")
    t.add_column("Cuotas rest.", justify="right")

    for d in debts:
        remaining = (d["total_installments"] or 0) - (d["paid_installments"] or 0)
        t.add_row(
            d["name"], d["debt_type"],
            cop(d["current_balance"]),
            cop(d["monthly_payment"]),
            pct(d["interest_rate_ea"]),
            str(remaining),
        )
    console.print(t)


def render_investments_table(investments: list):
    from utils.financial_calc import ea_to_mv
    t = Table(title="Inversiones activas", box=box.SIMPLE_HEAVY, show_footer=True)
    t.add_column("Plataforma", style="white")
    t.add_column("Nombre", style="dim")
    t.add_column("Capital", justify="right", style="cyan",
                 footer=f"[bold]{cop(sum(i['capital'] for i in investments))}[/bold]")
    t.add_column("Tasa EA", justify="right")
    t.add_column("Rend. mensual", justify="right", style="green")

    for inv in investments:
        ea = inv["interest_rate"] if inv["interest_type"] == "EA" else 0
        mv = ea_to_mv(ea) if ea else 0
        monthly = inv["capital"] * mv
        t.add_row(
            inv["platform"], inv["name"],
            cop(inv["capital"]),
            pct(ea),
            cop(monthly),
        )
    console.print(t)


def render_expense_breakdown(expenses_by_cat: dict):
    if not expenses_by_cat:
        return
    total = sum(expenses_by_cat.values())
    t = Table(title="Gastos por categoría", box=box.SIMPLE)
    t.add_column("Categoría")
    t.add_column("Monto", justify="right")
    t.add_column("% del total", justify="right")
    t.add_column("Barra")

    for cat, amount in sorted(expenses_by_cat.items(), key=lambda x: -x[1]):
        pct_val = amount / total * 100 if total else 0
        bar = "█" * int(pct_val / 5)
        t.add_row(cat, cop(amount), f"{pct_val:.1f}%", f"[dim]{bar}[/dim]")
    console.print(t)
