import { useState } from "react";
import { useIncomes } from "../api/queries";
import { useExpenses } from "../api/queries";
import { useBudgets } from "../api/queries";
import { MonthSelector } from "../components/MonthSelector";
import { StatCard } from "../components/StatCard";
import { formatCOP } from "../components/currency";

/**
 * Reportes: analytics e ingresos vs gastos por categoría.
 */
export function Reportes() {
  const [selectedYear, setSelectedYear] = useState<number>(
    new Date().getFullYear(),
  );
  const [selectedMonth, setSelectedMonth] = useState<number>(
    new Date().getMonth() + 1,
  );

  const { data: incomes, isLoading: incomesLoading } = useIncomes({
    year: selectedYear,
    month: selectedMonth,
  });
  const { data: expenses, isLoading: expensesLoading } = useExpenses({
    year: selectedYear,
    month: selectedMonth,
  });
  const { data: budgets, isLoading: budgetsLoading } = useBudgets({
    year: selectedYear,
    month: selectedMonth,
  });

  const incomeList = incomes ?? [];
  const expenseList = expenses ?? [];
  const budgetList = budgets ?? [];

  const totalIncome = incomeList.reduce((sum, i) => sum + i.amount, 0);
  const totalExpenses = expenseList.reduce((sum, e) => sum + e.amount, 0);
  const netSavings = totalIncome - totalExpenses;

  // Agrupar gastos por categoría
  const expenseByCategory = expenseList.reduce<Record<string, number>>(
    (acc, e) => {
      acc[e.category] = (acc[e.category] || 0) + e.amount;
      return acc;
    },
    {},
  );

  const expenseCategories = Object.entries(expenseByCategory).sort(
    (a, b) => b[1] - a[1],
  );

  if (incomesLoading || expensesLoading || budgetsLoading) {
    return <p>Cargando reportes...</p>;
  }

  return (
    <div style={{ maxWidth: "1200px", margin: "0 auto" }}>
      <header style={{ marginBottom: "1.5rem" }}>
        <h1 style={{ fontSize: "1.875rem", marginBottom: "0.25rem" }}>
          Reportes
        </h1>
        <MonthSelector
          year={selectedYear}
          month={selectedMonth}
          onChange={({ year, month }) => {
            setSelectedYear(year);
            setSelectedMonth(month);
          }}
        />
      </header>

      <div
        style={{
          display: "grid",
          gridTemplateColumns: "repeat(auto-fit, minmax(200px, 1fr))",
          gap: "1rem",
          marginBottom: "2rem",
        }}
      >
        <StatCard
          title="Ingresos totales"
          value={formatCOP(totalIncome)}
          variant="green"
        />
        <StatCard
          title="Gastos totales"
          value={formatCOP(totalExpenses)}
          variant="red"
        />
        <StatCard
          title="Ahorro neto"
          value={formatCOP(netSavings)}
          variant="blue"
        />
        <StatCard
          title="Tasa de ahorro"
          value={`${totalIncome > 0 ? ((netSavings / totalIncome) * 100).toFixed(1) : 0}%`}
          variant="indigo"
        />
      </div>

      <div
        style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "2rem" }}
      >
        <section
          style={{
            background: "#f9fafb",
            border: "1px solid #e5e7eb",
            borderRadius: "0.5rem",
            padding: "1.5rem",
          }}
        >
          <h2
            style={{
              fontSize: "1.125rem",
              marginBottom: "1rem",
              color: "#111827",
            }}
          >
            Gastos por categoría
          </h2>
          {expenseCategories.length === 0 ? (
            <p style={{ color: "#6b7280" }}>
              No hay datos de gastos para este mes.
            </p>
          ) : (
            <ul style={{ listStyle: "none", padding: 0, margin: 0 }}>
              {expenseCategories.map(([category, amount]) => {
                const pct =
                  totalExpenses > 0
                    ? ((amount / totalExpenses) * 100).toFixed(1)
                    : 0;
                return (
                  <li
                    key={category}
                    style={{
                      padding: "0.5rem 0",
                      borderBottom: "1px solid #e5e7eb",
                      display: "flex",
                      justifyContent: "space-between",
                    }}
                  >
                    <span>{category}</span>
                    <span style={{ fontWeight: "bold" }}>
                      {formatCOP(amount)} ({pct}%)
                    </span>
                  </li>
                );
              })}
            </ul>
          )}
        </section>

        <section
          style={{
            background: "#f9fafb",
            border: "1px solid #e5e7eb",
            borderRadius: "0.5rem",
            padding: "1.5rem",
          }}
        >
          <h2
            style={{
              fontSize: "1.125rem",
              marginBottom: "1rem",
              color: "#111827",
            }}
          >
            Presupuestos vs gastado
          </h2>
          {budgetList.length === 0 ? (
            <p style={{ color: "#6b7280" }}>
              No hay presupuestos registrados para este mes.
            </p>
          ) : (
            <table style={{ width: "100%", borderCollapse: "collapse" }}>
              <thead>
                <tr
                  style={{
                    textAlign: "left",
                    borderBottom: "2px solid #e5e7eb",
                  }}
                >
                  <th
                    style={{
                      padding: "0.75rem",
                      color: "#6b7280",
                      fontSize: "0.875rem",
                    }}
                  >
                    Categoría
                  </th>
                  <th
                    style={{
                      padding: "0.75rem",
                      color: "#6b7280",
                      fontSize: "0.875rem",
                      textAlign: "right",
                    }}
                  >
                    Asignado
                  </th>
                  <th
                    style={{
                      padding: "0.75rem",
                      color: "#6b7280",
                      fontSize: "0.875rem",
                      textAlign: "right",
                    }}
                  >
                    Gastado
                  </th>
                </tr>
              </thead>
              <tbody>
                {budgetList.map((budget) => (
                  <tr
                    key={budget.category}
                    style={{ borderBottom: "1px solid #e5e7eb" }}
                  >
                    <td style={{ padding: "0.75rem" }}>{budget.category}</td>
                    <td style={{ padding: "0.75rem", textAlign: "right" }}>
                      {formatCOP(budget.allocated_amount)}
                    </td>
                    <td style={{ padding: "0.75rem", textAlign: "right" }}>
                      {formatCOP(budget.spent_amount)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </section>
      </div>
    </div>
  );
}
