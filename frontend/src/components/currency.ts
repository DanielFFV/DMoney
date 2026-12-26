/**
 * Formatea un monto en COP (pesos colombianos) para mostrar en la UI.
 * Los montos se almacenan como enteros (COP), sin centavos.
 */
export function formatCOP(amount: number | null | undefined): string {
  if (amount === null || amount === undefined) return "-";
  return new Intl.NumberFormat("es-CO", {
    style: "currency",
    currency: "COP",
    minimumFractionDigits: 0,
    maximumFractionDigits: 0,
  }).format(amount);
}
