import { useState } from "react";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { zodResolver } from "@hookform/resolvers/zod";
import { useExpenses } from "../api/queries";
import { apiClient } from "../api/client";
import { MonthSelector } from "../components/MonthSelector";
import { formatCOP } from "../components/currency";

const ExpenseSchema = z.object({
  category: z.string().min(1, "La categoría es requerida"),
  amount: z.coerce.number().gt(0, "El monto debe ser mayor a 0"),
  description: z.string().max(200).optional(),
  date: z.string().min(1, "La fecha es requerida"),
  merchant: z.string().optional(),
});

type ExpenseFormData = z.infer<typeof ExpenseSchema>;

/**
 * Gastos: listado de gastos con formulario de creación.
 */
export function Gastos() {
  const [selectedYear, setSelectedYear] = useState<number>(
    new Date().getFullYear(),
  );
  const [selectedMonth, setSelectedMonth] = useState<number>(
    new Date().getMonth() + 1,
  );
  const [showForm, setShowForm] = useState(false);
  const [formData, setFormData] = useState<ExpenseFormData | null>(null);
  const [submitError, setSubmitError] = useState<string | null>(null);

  const {
    data: expenses,
    isLoading,
    isError,
  } = useExpenses({
    year: selectedYear,
    month: selectedMonth,
  });

  const expenseList =
    (expenses as
      | Array<{
          id: number;
          amount: number;
          category: string;
          description: string;
          merchant: string | null;
          spent_at: string;
        }>
      | undefined) ?? [];

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors },
  } = useForm<ExpenseFormData>({
    resolver: zodResolver(ExpenseSchema),
    defaultValues: {
      category: "",
      amount: 0,
      description: "",
      date: "",
      merchant: "",
    },
  });

  const onSubmit = async (data: ExpenseFormData) => {
    setSubmitError(null);
    try {
      await apiClient.post("/api/v1/expenses", {
        category: data.category,
        amount: Math.round(data.amount),
        description: data.description || "",
        date: data.date,
        merchant: data.merchant || undefined,
      });
      reset();
      setShowForm(false);
      setFormData(null);
    } catch (err) {
      setSubmitError(
        err instanceof Error
          ? err.message
          : "Error al guardar el gasto. Intenta de nuevo.",
      );
    }
  };

  const handleAdd = () => {
    setShowForm(true);
    setFormData({
      category: "",
      amount: 0,
      description: "",
      date: "",
      merchant: "",
    });
  };

  const handleCancel = () => {
    setShowForm(false);
    setFormData(null);
  };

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
            Gastos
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
          + Agregar gasto
        </button>
      </header>

      {isLoading && <p>Cargando gastos...</p>}
      {isError && <p style={{ color: "#b91c1c" }}>Error al cargar gastos.</p>}

      {!isLoading && !isError && (
        <div>
          {expenseList.length === 0 ? (
            <p style={{ color: "#6b7280" }}>
              No hay gastos registrados para este mes.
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
                    Fecha
                  </th>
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
                    }}
                  >
                    Comerciante
                  </th>
                  <th
                    style={{
                      padding: "0.75rem",
                      color: "#6b7280",
                      fontSize: "0.875rem",
                      textAlign: "right",
                    }}
                  >
                    Monto
                  </th>
                  <th
                    style={{
                      padding: "0.75rem",
                      color: "#6b7280",
                      fontSize: "0.875rem",
                    }}
                  >
                    Descripción
                  </th>
                </tr>
              </thead>
              <tbody>
                {expenseList.map((expense) => (
                  <tr
                    key={expense.id}
                    style={{ borderBottom: "1px solid #e5e7eb" }}
                  >
                    <td style={{ padding: "0.75rem" }}>
                      {expense.spent_at.slice(0, 10)}
                    </td>
                    <td style={{ padding: "0.75rem" }}>{expense.category}</td>
                    <td style={{ padding: "0.75rem" }}>
                      {expense.merchant ?? "-"}
                    </td>
                    <td
                      style={{
                        padding: "0.75rem",
                        textAlign: "right",
                        fontWeight: "bold",
                      }}
                    >
                      {formatCOP(expense.amount)}
                    </td>
                    <td style={{ padding: "0.75rem", color: "#6b7280" }}>
                      {expense.description}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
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
            Nuevo gasto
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
                Monto (COP)
              </label>
              <input
                {...register("amount")}
                type="number"
                style={{
                  width: "100%",
                  padding: "0.5rem",
                  border: "1px solid #d1d5db",
                  borderRadius: "0.375rem",
                }}
              />
              {errors.amount && (
                <p
                  style={{
                    color: "#b91c1c",
                    fontSize: "0.875rem",
                    marginTop: "0.25rem",
                  }}
                >
                  {errors.amount.message}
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
                Fecha
              </label>
              <input
                {...register("date")}
                type="date"
                style={{
                  width: "100%",
                  padding: "0.5rem",
                  border: "1px solid #d1d5db",
                  borderRadius: "0.375rem",
                }}
              />
              {errors.date && (
                <p
                  style={{
                    color: "#b91c1c",
                    fontSize: "0.875rem",
                    marginTop: "0.25rem",
                  }}
                >
                  {errors.date.message}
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
                Comerciante
              </label>
              <input
                {...register("merchant")}
                style={{
                  width: "100%",
                  padding: "0.5rem",
                  border: "1px solid #d1d5db",
                  borderRadius: "0.375rem",
                }}
              />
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
                Descripción
              </label>
              <input
                {...register("description")}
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
