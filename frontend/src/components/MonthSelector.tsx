import { useState, useId } from "react";

/**
 * Selector de mes y año. Llama a onChange con { year, month } cuando cambia.
 */
export function MonthSelector({
  year,
  month,
  onChange,
}: {
  year: number;
  month: number;
  onChange: (value: { year: number; month: number }) => void;
}) {
  const [selectedYear, setSelectedYear] = useState<number>(year);
  const [selectedMonth, setSelectedMonth] = useState<number>(month);

  const months = [
    { value: 1, label: "Enero" },
    { value: 2, label: "Febrero" },
    { value: 3, label: "Marzo" },
    { value: 4, label: "Abril" },
    { value: 5, label: "Mayo" },
    { value: 6, label: "Junio" },
    { value: 7, label: "Julio" },
    { value: 8, label: "Agosto" },
    { value: 9, label: "Septiembre" },
    { value: 10, label: "Octubre" },
    { value: 11, label: "Noviembre" },
    { value: 12, label: "Diciembre" },
  ];

  const currentYear = new Date().getFullYear();
  const years = Array.from({ length: 10 }, (_, i) => currentYear - 5 + i);

  // IDs únicos por instancia para evitar ids HTML duplicados cuando el
  // componente se monta más de una vez en la página.
  const monthId = useId();
  const yearId = useId();

  return (
    <div
      style={{
        display: "flex",
        alignItems: "center",
        gap: "0.75rem",
        fontSize: "0.875rem",
        color: "#374151",
      }}
    >
      <label htmlFor={monthId}>Mes:</label>
      <select
        id={monthId}
        value={selectedMonth}
        onChange={(e) => {
          const m = parseInt(e.target.value, 10);
          setSelectedMonth(m);
          onChange({ year: selectedYear, month: m });
        }}
        style={{
          padding: "0.25rem 0.5rem",
          border: "1px solid #d1d5db",
          borderRadius: "0.375rem",
        }}
      >
        {months.map((m) => (
          <option key={m.value} value={m.value}>
            {m.label}
          </option>
        ))}
      </select>
      <label htmlFor={yearId}>Año:</label>
      <select
        id={yearId}
        value={selectedYear}
        onChange={(e) => {
          const y = parseInt(e.target.value, 10);
          setSelectedYear(y);
          onChange({ year: y, month: selectedMonth });
        }}
        style={{
          padding: "0.25rem 0.5rem",
          border: "1px solid #d1d5db",
          borderRadius: "0.375rem",
        }}
      >
        {years.map((y) => (
          <option key={y} value={y}>
            {y}
          </option>
        ))}
      </select>
    </div>
  );
}
