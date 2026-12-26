import { useState } from "react";
import { useQueryClient } from "@tanstack/react-query";
import {
  useIncomes,
  useExpenses,
  useDebts,
  useInvestments,
  useCashFlow,
} from "../api/queries";
import { MonthSelector } from "../components/MonthSelector";
import { formatCOP } from "../components/currency";

/**
 * Dashboard: vista general con métricas clave y resumen financiero.
 */
export function Dashboard() {
  const [selectedYear, setSelectedYear] = useState<number>(
    new Date().getFullYear(),
  );
  const [selectedMonth, setSelectedMonth] = useState<number>(
    new Date().getMonth() + 1,
  );

  const queryClient = useQueryClient();

  const incomesQuery = useIncomes({ year: selectedYear, month: selectedMonth });
  const expensesQuery = useExpenses({
    year: selectedYear,
    month: selectedMonth,
  });
  const debtsQuery = useDebts();
  const investmentsQuery = useInvestments();
  const cashFlowQuery = useCashFlow({
    year: selectedYear,
    month: selectedMonth,
  });

  const incomes =
    (incomesQuery.data as Array<{ amount: number }> | undefined) ?? [];
  const expenses =
    (expensesQuery.data as Array<{ amount: number }> | undefined) ?? [];
  const debts =
    (debtsQuery.data as Array<{ current_balance: number }> | undefined) ?? [];
  const investments =
    (investmentsQuery.data as Array<{ current_value: number }> | undefined) ??
    [];
  const cashFlows =
    (cashFlowQuery.data as
      Array<{ amount: number; running_balance: number }> | undefined) ?? [];

  const totalIncome = incomes.reduce((sum, i) => sum + i.amount, 0);
  const totalExpenses = expenses.reduce((sum, e) => sum + e.amount, 0);
  const totalDebt = debts.reduce((sum, d) => sum + d.current_balance, 0);
  const totalInvested = investments.reduce(
    (sum, inv) => sum + inv.current_value,
    0,
  );
  const netSavings = totalIncome - totalExpenses;
  const latestBalance =
    cashFlows.length > 0 ? cashFlows[cashFlows.length - 1].running_balance : 0;

  const handleRefresh = () => {
    queryClient.invalidateQueries({ queryKey: ["incomes"] });
    queryClient.invalidateQueries({ queryKey: ["expenses"] });
    queryClient.invalidateQueries({ queryKey: ["debts"] });
    queryClient.invalidateQueries({ queryKey: ["investments"] });
    queryClient.invalidateQueries({ queryKey: ["cashFlow"] });
  };

  return (
    <div style={{ maxWidth: "1200px", margin: "0 auto" }}>
      <header style={{ marginBottom: "2rem" }}>
        <h1 style={{ fontSize: "1.875rem", marginBottom: "0.5rem" }}>
          Dashboard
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

      {/* Métricas clave */}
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
          title="Total deudas"
          value={formatCOP(totalDebt)}
          variant="orange"
        />
        <StatCard
          title="Inversiones"
          value={formatCOP(totalInvested)}
          variant="purple"
        />
        <StatCard
          title="Saldo corriente"
          value={formatCOP(latestBalance)}
          variant="indigo"
        />
      </div>

      <div
        style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "2rem" }}
      >
        <section
          style={{
            background: "#f9fafb",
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
            Resumen del mes
          </h2>
          <p>Ingresos: {formatCOP(totalIncome)}</p>
          <p>Gastos: {formatCOP(totalExpenses)}</p>
          <p
            style={{
              fontWeight: "bold",
              color: netSavings >= 0 ? "#15803d" : "#b91c1c",
            }}
          >
            Ahorro neto: {formatCOP(netSavings)}
          </p>
        </section>

        <section
          style={{
            background: "#f9fafb",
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
            Acciones
          </h2>
          <button
            onClick={handleRefresh}
            style={{
              padding: "0.5rem 1rem",
              background: "#2563eb",
              color: "white",
              border: "none",
              borderRadius: "0.375rem",
              cursor: "pointer",
              marginRight: "0.5rem",
            }}
          >
            Actualizar datos
          </button>
          <p
            style={{
              fontSize: "0.875rem",
              color: "#6b7280",
              marginTop: "1rem",
            }}
          >
            Selecciona un mes diferente para ver su resumen.
          </p>
        </section>
      </div>

      <section
        style={{
          marginTop: "2rem",
          background: "#f9fafb",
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
          Deudas activas
        </h2>
        {debts.length === 0 ? (
          <p style={{ color: "#6b7280" }}>No hay deudas registradas.</p>
        ) : (
          <ul style={{ listStyle: "none", padding: 0, margin: 0 }}>
            {debts.map((debt) => (
              <li
                key={debt.current_balance}
                style={{
                  padding: "0.5rem 0",
                  borderBottom: "1px solid #e5e7eb",
                }}
              >
                <strong>{formatCOP(debt.current_balance)}</strong>
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  );
}

interface StatCardProps {
  title: string;
  value: string;
  variant: "green" | "red" | "blue" | "orange" | "purple" | "indigo";
}

function StatCard({ title, value, variant }: StatCardProps) {
  const variantColors: Record<string, string> = {
    green: "#15803d",
    red: "#b91c1c",
    blue: "#2563eb",
    orange: "#d97706",
    purple: "#7e22ce",
    indigo: "#4338ca",
  };

  return (
    <div
      style={{
        background: "#ffffff",
        border: "1px solid #e5e7eb",
        borderRadius: "0.5rem",
        padding: "1rem",
        borderTop: `4px solid ${variantColors[variant]}`,
      }}
    >
      <p
        style={{
          fontSize: "0.875rem",
          color: "#6b7280",
          margin: 0,
          marginBottom: "0.5rem",
        }}
      >
        {title}
      </p>
      <p
        style={{
          fontSize: "1.5rem",
          fontWeight: "bold",
          color: "#111827",
          margin: 0,
        }}
      >
        {value}
      </p>
    </div>
  );
}
