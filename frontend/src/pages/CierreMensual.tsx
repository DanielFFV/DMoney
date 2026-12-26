import { useState } from "react";
import { useMonthClose } from "../api/queries";
import { MonthSelector } from "../components/MonthSelector";
import { formatCOP } from "../components/currency";

/**
 * Cierre mensual: resumen del cierre de mes con métricas de ahorro y patrimonio.
 */
export function CierreMensual() {
  const [selectedYear, setSelectedYear] = useState<number>(
    new Date().getFullYear(),
  );
  const [selectedMonth, setSelectedMonth] = useState<number>(
    new Date().getMonth() + 1,
  );

  const {
    data: monthClose,
    isLoading,
    isError,
  } = useMonthClose({
    year: selectedYear,
    month: selectedMonth,
  });

  const close = monthClose as {
    period_start: string;
    period_end: string;
    total_income: number;
    total_expenses: number;
    net_savings: number;
    net_worth: number;
    savings_rate: number;
    total_debt_balance: number;
    total_investment_value: number;
    debt_paid_this_month: number;
    is_closed: boolean;
  } | null;

  if (isLoading) return <p>Cargando cierre mensual...</p>;
  if (isError)
    return (
      <p style={{ color: "#b91c1c" }}>Error al cargar el cierre mensual.</p>
    );

  if (!close) {
    return (
      <div style={{ maxWidth: "1200px", margin: "0 auto", padding: "2rem" }}>
        <h1 style={{ fontSize: "1.875rem", marginBottom: "1rem" }}>
          Cierre mensual
        </h1>
        <p style={{ color: "#6b7280" }}>
          No hay un cierre mensual registrado para
          {selectedMonth.toString().padStart(2, "0")}/{selectedYear}.
        </p>
      </div>
    );
  }

  return (
    <div style={{ maxWidth: "1200px", margin: "0 auto" }}>
      <header style={{ marginBottom: "1.5rem" }}>
        <h1 style={{ fontSize: "1.875rem", marginBottom: "0.25rem" }}>
          Cierre mensual
        </h1>
        <MonthSelector
          year={selectedYear}
          month={selectedMonth}
          onChange={({ year, month }) => {
            setSelectedYear(year);
            setSelectedMonth(month);
          }}
        />
        {close && (
          <p style={{ color: "#6b7280", marginTop: "0.5rem" }}>
            Período: {close.period_start.slice(0, 10)} →{" "}
            {close.period_end.slice(0, 10)}
          </p>
        )}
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
          value={formatCOP(close.total_income)}
          variant="green"
        />
        <StatCard
          title="Gastos totales"
          value={formatCOP(close.total_expenses)}
          variant="red"
        />
        <StatCard
          title="Ahorro neto"
          value={formatCOP(close.net_savings)}
          variant="blue"
        />
        <StatCard
          title="Tasa de ahorro"
          value={`${(close.savings_rate * 100).toFixed(1)}%`}
          variant="indigo"
        />
        <StatCard
          title="Patrimonio neto"
          value={formatCOP(close.net_worth)}
          variant="purple"
        />
        <StatCard
          title="Saldo deudas"
          value={formatCOP(close.total_debt_balance)}
          variant="orange"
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
            Resumen del cierre
          </h2>
          <p>Ingresos: {formatCOP(close.total_income)}</p>
          <p>Gastos: {formatCOP(close.total_expenses)}</p>
          <p>
            Deudas pagadas este mes: {formatCOP(close.debt_paid_this_month)}
          </p>
          <p>Valor inversiones: {formatCOP(close.total_investment_value)}</p>
          <p style={{ fontWeight: "bold", marginTop: "1rem" }}>
            Estado: {close.is_closed ? "Cerrado" : "Abierto"}
          </p>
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
            Evolución del patrimonio
          </h2>
          <p style={{ color: "#6b7280" }}>{formatCOP(close.net_worth)}</p>
          <p style={{ color: "#6b7280", fontSize: "0.875rem" }}>
            El patrimonio neto se calcula como activos menos pasivos.
          </p>
        </section>
      </div>
    </div>
  );
}

interface StatCardProps {
  title: string;
  value: string;
  variant: "green" | "red" | "blue" | "indigo" | "purple" | "orange";
}

function StatCard({ title, value, variant }: StatCardProps) {
  const variantColors: Record<string, string> = {
    green: "#15803d",
    red: "#b91c1c",
    blue: "#2563eb",
    indigo: "#4338ca",
    purple: "#7e22ce",
    orange: "#d97706",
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
