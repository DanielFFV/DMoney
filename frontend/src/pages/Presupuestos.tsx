import { useState } from "react";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { zodResolver } from "@hookform/resolvers/zod";
import { useBudgets } from "../api/queries";
import { apiClient } from "../api/client";
import { MonthSelector } from "../components/MonthSelector";
import { formatCOP } from "../components/currency";

const BudgetSchema = z.object({
  category: z.string().min(1, "La categoría es requerida"),
  allocated_amount: z.coerce
    .number()
    .gt(0, "El monto asignado debe ser mayor a 0"),
  period_start: z.string().min(1, "La fecha de inicio es requerida"),
  period_end: z.string().min(1, "La fecha de fin es requerida"),
  subcategory: z.string().optional(),
  notes: z.string().optional(),
});

type BudgetFormData = z.infer<typeof BudgetSchema>;

/**
 * Presupuestos: listado de presupuestos con monto asignado vs gastado.
 */
export function Presupuestos() {
  const [selectedYear, setSelectedYear] = useState<number>(
    new Date().getFullYear(),
  );
  const [selectedMonth, setSelectedMonth] = useState<number>(
    new Date().getMonth() + 1,
  );
  const [showForm, setShowForm] = useState(false);
  const [formData, setFormData] = useState<BudgetFormData | null>(null);
  const [submitError, setSubmitError] = useState<string | null>(null);

  const {
    data: budgets,
    isLoading,
    isError,
  } = useBudgets({
    year: selectedYear,
    month: selectedMonth,
  });

  const budgetList =
    (budgets as
      | Array<{
          id: number;
          category: string;
          subcategory: string | null;
          allocated_amount: number;
          spent_amount: number;
          alert_threshold_pct: number;
          alert_triggered: boolean;
          period_start: string;
          period_end: string;
        }>
      | undefined) ?? [];

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors },
  } = useForm<BudgetFormData>({
    resolver: zodResolver(BudgetSchema),
    defaultValues: {
      category: "",
      allocated_amount: 0,
      period_start: "",
      period_end: "",
      subcategory: "",
      notes: "",
    },
  });

  const onSubmit = async (data: BudgetFormData) => {
    setSubmitError(null);
    try {
      await apiClient.post("/api/v1/budgets", {
        category: data.category,
        allocated_amount: Math.round(data.allocated_amount),
        period_start: data.period_start,
        period_end: data.period_end,
        subcategory: data.subcategory || undefined,
        notes: data.notes || undefined,
      });
      reset();
      setShowForm(false);
      setFormData(null);
    } catch (err) {
      setSubmitError(
        err instanceof Error
          ? err.message
          : "Error al guardar el presupuesto. Intenta de nuevo.",
      );
    }
  };

  const handleAdd = () => {
    setShowForm(true);
    setFormData({
      category: "",
      allocated_amount: 0,
      period_start: "",
      period_end: "",
      subcategory: "",
      notes: "",
    });
  };

  const handleCancel = () => {
    setShowForm(false);
    setFormData(null);
  };

  if (isLoading) return <p>Cargando presupuestos...</p>;
  if (isError)
    return <p style={{ color: "#b91c1c" }}>Error al cargar presupuestos.</p>;

  return (
    <div style={{ maxWidth: "1200px", margin: "0 auto" }}>
      <header
        style={{
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          marginBottom: "1.5rem",
        }}
      >
        <div>
          <h1 style={{ fontSize: "1.875rem", marginBottom: "0.25rem" }}>
            Presupuestos
          </h1>
          <MonthSelector
            year={selectedYear}
            month={selectedMonth}
            onChange={({ year, month }) => {
              setSelectedYear(year);
              setSelectedMonth(month);
            }}
          />
        </div>
        <button
          onClick={handleAdd}
          style={{
            padding: "0.5rem 1rem",
            background: "#2563eb",
            color: "white",
            border: "none",
            borderRadius: "0.375rem",
            cursor: "pointer",
          }}
        >
          + Agregar presupuesto
        </button>
      </header>

      {budgetList.length === 0 ? (
        <p style={{ color: "#6b7280" }}>
          No hay presupuestos registrados para este mes.
        </p>
      ) : (
        <table style={{ width: "100%", borderCollapse: "collapse" }}>
          <thead>
            <tr
              style={{ textAlign: "left", borderBottom: "2px solid #e5e7eb" }}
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
              <th
                style={{
                  padding: "0.75rem",
                  color: "#6b7280",
                  fontSize: "0.875rem",
                  textAlign: "right",
                }}
              >
                Uso
              </th>
              <th
                style={{
                  padding: "0.75rem",
                  color: "#6b7280",
                  fontSize: "0.875rem",
                }}
              >
                Alerta
              </th>
              <th
                style={{
                  padding: "0.75rem",
                  color: "#6b7280",
                  fontSize: "0.875rem",
                }}
              >
                Período
              </th>
            </tr>
          </thead>
          <tbody>
            {budgetList.map((budget) => {
              const pct = (budget.spent_amount / budget.allocated_amount) * 100;
              const alerted =
                budget.alert_triggered || pct >= budget.alert_threshold_pct;
              return (
                <tr
                  key={budget.id}
                  style={{ borderBottom: "1px solid #e5e7eb" }}
                >
                  <td style={{ padding: "0.75rem", fontWeight: "500" }}>
                    {budget.category}
                    {budget.subcategory ? ` (${budget.subcategory})` : ""}
                  </td>
                  <td style={{ padding: "0.75rem", textAlign: "right" }}>
                    {formatCOP(budget.allocated_amount)}
                  </td>
                  <td style={{ padding: "0.75rem", textAlign: "right" }}>
                    {formatCOP(budget.spent_amount)}
                  </td>
                  <td
                    style={{
                      padding: "0.75rem",
                      textAlign: "right",
                      fontWeight: "bold",
                      color: alerted ? "#b91c1c" : "#15803d",
                    }}
                  >
                    {pct.toFixed(0)}%
                  </td>
                  <td style={{ padding: "0.75rem" }}>
                    {alerted ? (
                      <span style={{ color: "#b91c1c", fontSize: "0.875rem" }}>
                        ⚠ Límite alcanzado
                      </span>
                    ) : (
                      <span style={{ color: "#15803d", fontSize: "0.875rem" }}>
                        OK
                      </span>
                    )}
                  </td>
                  <td
                    style={{
                      padding: "0.75rem",
                      color: "#6b7280",
                      fontSize: "0.875rem",
                    }}
                  >
                    {budget.period_start.slice(0, 10)} →{" "}
                    {budget.period_end.slice(0, 10)}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      )}

      {showForm && formData && (
        <div
          style={{
            background: "#f9fafb",
            border: "1px solid #e5e7eb",
            borderRadius: "0.5rem",
            padding: "1.5rem",
            marginTop: "1.5rem",
          }}
        >
          <h2
            style={{ marginTop: 0, marginBottom: "1rem", fontSize: "1.25rem" }}
          >
            Nuevo presupuesto
          </h2>
          {submitError && (
            <p
              style={{
                color: "#b91c1c",
                fontSize: "0.875rem",
                marginBottom: "1rem",
              }}
            >
              {submitError}
            </p>
          )}
          <form
            onSubmit={handleSubmit(onSubmit)}
            style={{
              display: "grid",
              gridTemplateColumns: "1fr 1fr 1fr 1fr 1fr",
              gap: "1rem",
            }}
          >
            <div>
              <label
                style={{
                  display: "block",
                  fontSize: "0.875rem",
                  color: "#6b7280",
                  marginBottom: "0.25rem",
                }}
              >
                Categoría
              </label>
              <input
                {...register("category")}
                style={{
                  width: "100%",
                  padding: "0.5rem",
                  border: "1px solid #d1d5db",
                  borderRadius: "0.375rem",
                }}
              />
              {errors.category && (
                <p
                  style={{
                    color: "#b91c1c",
                    fontSize: "0.875rem",
                    marginTop: "0.25rem",
                  }}
                >
                  {errors.category.message}
                </p>
              )}
            </div>
            <div>
              <label
                style={{
                  display: "block",
                  fontSize: "0.875rem",
                  color: "#6b7280",
                  marginBottom: "0.25rem",
                }}
              >
                Monto asignado (COP)
              </label>
              <input
                {...register("allocated_amount")}
                type="number"
                style={{
                  width: "100%",
                  padding: "0.5rem",
                  border: "1px solid #d1d5db",
                  borderRadius: "0.375rem",
                }}
              />
              {errors.allocated_amount && (
                <p
                  style={{
                    color: "#b91c1c",
                    fontSize: "0.875rem",
                    marginTop: "0.25rem",
                  }}
                >
                  {errors.allocated_amount.message}
                </p>
              )}
            </div>
            <div>
              <label
                style={{
                  display: "block",
                  fontSize: "0.875rem",
                  color: "#6b7280",
                  marginBottom: "0.25rem",
                }}
              >
                Fecha inicio
              </label>
              <input
                {...register("period_start")}
                type="date"
                style={{
                  width: "100%",
                  padding: "0.5rem",
                  border: "1px solid #d1d5db",
                  borderRadius: "0.375rem",
                }}
              />
              {errors.period_start && (
                <p
                  style={{
                    color: "#b91c1c",
                    fontSize: "0.875rem",
                    marginTop: "0.25rem",
                  }}
                >
                  {errors.period_start.message}
                </p>
              )}
            </div>
            <div>
              <label
                style={{
                  display: "block",
                  fontSize: "0.875rem",
                  color: "#6b7280",
                  marginBottom: "0.25rem",
                }}
              >
                Fecha fin
              </label>
              <input
                {...register("period_end")}
                type="date"
                style={{
                  width: "100%",
                  padding: "0.5rem",
                  border: "1px solid #d1d5db",
                  borderRadius: "0.375rem",
                }}
              />
              {errors.period_end && (
                <p
                  style={{
                    color: "#b91c1c",
                    fontSize: "0.875rem",
                    marginTop: "0.25rem",
                  }}
                >
                  {errors.period_end.message}
                </p>
              )}
            </div>
            <div>
              <label
                style={{
                  display: "block",
                  fontSize: "0.875rem",
                  color: "#6b7280",
                  marginBottom: "0.25rem",
                }}
              >
                Subcategoría
              </label>
              <input
                {...register("subcategory")}
                style={{
                  width: "100%",
                  padding: "0.5rem",
                  border: "1px solid #d1d5db",
                  borderRadius: "0.375rem",
                }}
              />
            </div>
            <div
              style={{ gridColumn: "span 5", display: "flex", gap: "0.5rem" }}
            >
              <button
                type="submit"
                style={{
                  padding: "0.5rem 1rem",
                  background: "#2563eb",
                  color: "white",
                  border: "none",
                  borderRadius: "0.375rem",
                  cursor: "pointer",
                }}
              >
                Guardar
              </button>
              <button
                type="button"
                onClick={handleCancel}
                style={{
                  padding: "0.5rem 1rem",
                  background: "#f3f4f6",
                  color: "#374151",
                  border: "1px solid #d1d5db",
                  borderRadius: "0.375rem",
                  cursor: "pointer",
                }}
              >
                Cancelar
              </button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}
