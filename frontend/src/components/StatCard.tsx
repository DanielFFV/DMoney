import { StatCardVariant } from "../api/types";

/**
 * Tarjeta de métrica compartida. Se usa en Dashboard, Cierre mensual y Reportes.
 * Evita duplicar el mismo componente en tres páginas con uniones de variantes
 * ligeramente distintas.
 */
interface StatCardProps {
  title: string;
  value: string;
  variant: StatCardVariant;
}

const variantColors: Record<StatCardVariant, string> = {
  green: "#15803d",
  red: "#b91c1c",
  blue: "#2563eb",
  orange: "#d97706",
  purple: "#7e22ce",
  indigo: "#4338ca",
};

export function StatCard({ title, value, variant }: StatCardProps) {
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
