import { useDebts } from "../api/queries";
import { formatCOP } from "../components/currency";

/**
 * Deudas: listado de deudas activas con saldo y tasa.
 */
export function Deudas() {
  const { data: debts, isLoading, isError } = useDebts();

  const debtList =
    (debts as
      | Array<{
          id: number;
          name: string;
          institution: string;
          debt_type: string;
          current_balance: number;
          ea_rate: number;
          mv_rate: number;
          monthly_fee: number | null;
          next_payment_date: string;
          is_active: boolean;
        }>
      | undefined) ?? [];

  if (isLoading) return <p>Cargando deudas...</p>;
  if (isError)
    return <p style={{ color: "#b91c1c" }}>Error al cargar deudas.</p>;

  return (
    <div style={{ maxWidth: "1200px", margin: "0 auto" }}>
      <header style={{ marginBottom: "1.5rem" }}>
        <h1 style={{ fontSize: "1.875rem", marginBottom: "0.25rem" }}>
          Deudas
        </h1>
        <p style={{ color: "#6b7280" }}>
          Tus deudas activas y saldos pendientes.
        </p>
      </header>

      {debtList.length === 0 ? (
        <p style={{ color: "#6b7280" }}>No hay deudas registradas.</p>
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
                Nombre
              </th>
              <th
                style={{
                  padding: "0.75rem",
                  color: "#6b7280",
                  fontSize: "0.875rem",
                }}
              >
                Institución
              </th>
              <th
                style={{
                  padding: "0.75rem",
                  color: "#6b7280",
                  fontSize: "0.875rem",
                }}
              >
                Tipo
              </th>
              <th
                style={{
                  padding: "0.75rem",
                  color: "#6b7280",
                  fontSize: "0.875rem",
                  textAlign: "right",
                }}
              >
                Saldo actual
              </th>
              <th
                style={{
                  padding: "0.75rem",
                  color: "#6b7280",
                  fontSize: "0.875rem",
                  textAlign: "right",
                }}
              >
                Tasa EA
              </th>
              <th
                style={{
                  padding: "0.75rem",
                  color: "#6b7280",
                  fontSize: "0.875rem",
                }}
              >
                Próximo pago
              </th>
            </tr>
          </thead>
          <tbody>
            {debtList.map((debt) => (
              <tr key={debt.id} style={{ borderBottom: "1px solid #e5e7eb" }}>
                <td style={{ padding: "0.75rem", fontWeight: "500" }}>
                  {debt.name}
                </td>
                <td style={{ padding: "0.75rem" }}>{debt.institution}</td>
                <td style={{ padding: "0.75rem", color: "#6b7280" }}>
                  {debt.debt_type}
                </td>
                <td
                  style={{
                    padding: "0.75rem",
                    textAlign: "right",
                    fontWeight: "bold",
                  }}
                >
                  {formatCOP(debt.current_balance)}
                </td>
                <td style={{ padding: "0.75rem", textAlign: "right" }}>
                  {(debt.ea_rate * 100).toFixed(2)}%
                </td>
                <td style={{ padding: "0.75rem" }}>
                  {debt.next_payment_date.slice(0, 10)}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}
