import { useInvestments } from "../api/queries";
import { formatCOP } from "../components/currency";

/**
 * Inversiones: listado de inversiones activas con valor actual.
 */
export function Inversiones() {
  const { data: investments, isLoading, isError } = useInvestments();

  const investmentList =
    (investments as
      | Array<{
          id: number;
          name: string;
          institution: string;
          investment_type: string;
          invested_amount: number;
          current_value: number;
          start_date: string;
          is_active: boolean;
          ea_return: number | null;
        }>
      | undefined) ?? [];

  if (isLoading) return <p>Cargando inversiones...</p>;
  if (isError)
    return <p style={{ color: "#b91c1c" }}>Error al cargar inversiones.</p>;

  const totalInvested = investmentList.reduce(
    (sum, inv) => sum + inv.invested_amount,
    0,
  );
  const totalCurrent = investmentList.reduce(
    (sum, inv) => sum + inv.current_value,
    0,
  );

  return (
    <div style={{ maxWidth: "1200px", margin: "0 auto" }}>
      <header style={{ marginBottom: "1.5rem" }}>
        <h1 style={{ fontSize: "1.875rem", marginBottom: "0.25rem" }}>
          Inversiones
        </h1>
        <p style={{ color: "#6b7280" }}>Tus inversiones y su valor actual.</p>
      </header>

      <div
        style={{
          background: "#f9fafb",
          border: "1px solid #e5e7eb",
          borderRadius: "0.5rem",
          padding: "1rem",
          marginBottom: "1.5rem",
          display: "flex",
          gap: "2rem",
        }}
      >
        <div>
          <p style={{ color: "#6b7280", margin: 0, fontSize: "0.875rem" }}>
            Invertido
          </p>
          <p style={{ margin: 0, fontWeight: "bold", fontSize: "1.125rem" }}>
            {formatCOP(totalInvested)}
          </p>
        </div>
        <div>
          <p style={{ color: "#6b7280", margin: 0, fontSize: "0.875rem" }}>
            Valor actual
          </p>
          <p style={{ margin: 0, fontWeight: "bold", fontSize: "1.125rem" }}>
            {formatCOP(totalCurrent)}
          </p>
        </div>
        <div>
          <p style={{ color: "#6b7280", margin: 0, fontSize: "0.875rem" }}>
            Ganancia/pérdida
          </p>
          <p
            style={{
              margin: 0,
              fontWeight: "bold",
              fontSize: "1.125rem",
              color: totalCurrent >= totalInvested ? "#15803d" : "#b91c1c",
            }}
          >
            {formatCOP(totalCurrent - totalInvested)}
          </p>
        </div>
      </div>

      {investmentList.length === 0 ? (
        <p style={{ color: "#6b7280" }}>No hay inversiones registradas.</p>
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
                Invertido
              </th>
              <th
                style={{
                  padding: "0.75rem",
                  color: "#6b7280",
                  fontSize: "0.875rem",
                  textAlign: "right",
                }}
              >
                Valor actual
              </th>
              <th
                style={{
                  padding: "0.75rem",
                  color: "#6b7280",
                  fontSize: "0.875rem",
                  textAlign: "right",
                }}
              >
                Rendimiento
              </th>
              <th
                style={{
                  padding: "0.75rem",
                  color: "#6b7280",
                  fontSize: "0.875rem",
                }}
              >
                Fecha inicio
              </th>
            </tr>
          </thead>
          <tbody>
            {investmentList.map((inv) => (
              <tr key={inv.id} style={{ borderBottom: "1px solid #e5e7eb" }}>
                <td style={{ padding: "0.75rem", fontWeight: "500" }}>
                  {inv.name}
                </td>
                <td style={{ padding: "0.75rem" }}>{inv.institution}</td>
                <td style={{ padding: "0.75rem", color: "#6b7280" }}>
                  {inv.investment_type}
                </td>
                <td style={{ padding: "0.75rem", textAlign: "right" }}>
                  {formatCOP(inv.invested_amount)}
                </td>
                <td
                  style={{
                    padding: "0.75rem",
                    textAlign: "right",
                    fontWeight: "bold",
                  }}
                >
                  {formatCOP(inv.current_value)}
                </td>
                <td
                  style={{
                    padding: "0.75rem",
                    textAlign: "right",
                    color:
                      inv.current_value >= inv.invested_amount
                        ? "#15803d"
                        : "#b91c1c",
                  }}
                >
                  {formatCOP(inv.current_value - inv.invested_amount)}
                </td>
                <td style={{ padding: "0.75rem" }}>
                  {inv.start_date.slice(0, 10)}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}
