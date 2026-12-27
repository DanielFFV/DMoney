import { useQuery, QueryClient } from "@tanstack/react-query";
import { apiClient } from "./client";
import {
  INCOMES,
  EXPENSES,
  DEBTS,
  INVESTMENTS,
  BUDGETS,
  PAYSLIPS,
  BILLS,
  CASH_FLOW,
  MONTH_CLOSE,
} from "./endpoints";
import type {
  Income,
  Expense,
  Debt,
  Investment,
  Budget,
  CashFlow,
  MonthClose,
} from "./types";

export const queryClient = new QueryClient();

async function get<TData>(url: string): Promise<TData> {
  const res = await apiClient.get<TData>(url);
  return res.data;
}

/** Builds a URL with query string from optional params. */
function withQuery(
  base: string,
  params?: Record<string, string | number>,
): string {
  if (!params) return base;
  const search = new URLSearchParams();
  for (const [key, value] of Object.entries(params)) {
    if (value !== undefined && value !== null) {
      search.set(key, String(value));
    }
  }
  const qs = search.toString();
  return qs ? `${base}?${qs}` : base;
}

/** Ingresos del mes (year y month requeridos). */
export function useIncomes(opts?: { year?: number; month?: number }) {
  return useQuery({
    queryKey: ["incomes", opts],
    queryFn: async () => get<Income[]>(withQuery(`${INCOMES}/monthly`, opts)),
  });
}

/** Gastos del mes. */
export function useExpenses(opts?: { year?: number; month?: number }) {
  return useQuery({
    queryKey: ["expenses", opts],
    queryFn: async () => get<Expense[]>(withQuery(`${EXPENSES}/monthly`, opts)),
  });
}

/** Deudas activas del usuario. */
export function useDebts() {
  return useQuery({
    queryKey: ["debts", "active"],
    queryFn: async () => get<Debt[]>(`${DEBTS}/active`),
  });
}

/** Inversiones activas del usuario. */
export function useInvestments() {
  return useQuery({
    queryKey: ["investments", "active"],
    queryFn: async () => get<Investment[]>(`${INVESTMENTS}/active`),
  });
}

/** Presupuestos de un mes. */
export function useBudgets(opts?: { year?: number; month?: number }) {
  return useQuery({
    queryKey: ["budgets", opts],
    queryFn: async () => get<Budget[]>(withQuery(`${BUDGETS}/monthly`, opts)),
  });
}

/** Nóminas de un mes. */
export function usePayslips(opts?: { year?: number; month?: number }) {
  return useQuery({
    queryKey: ["payslips", opts],
    queryFn: async () => get<unknown[]>(withQuery(`${PAYSLIPS}/monthly`, opts)),
  });
}

/** Facturas próximas a vencer. */
export function useBills(opts?: { days?: number }) {
  return useQuery({
    queryKey: ["bills", "upcoming", opts],
    queryFn: async () => get<unknown[]>(withQuery(`${BILLS}/upcoming`, opts)),
  });
}

/** Flujo de caja de un mes. */
export function useCashFlow(opts?: { year?: number; month?: number }) {
  return useQuery({
    queryKey: ["cashFlow", opts],
    queryFn: async () =>
      get<CashFlow[]>(withQuery(`${CASH_FLOW}/monthly`, opts)),
  });
}

/** Cierre de mes (devuelve un solo objeto o null). */
export function useMonthClose(opts?: { year?: number; month?: number }) {
  return useQuery({
    queryKey: ["monthClose", opts],
    queryFn: async () =>
      get<MonthClose | null>(withQuery(`${MONTH_CLOSE}/monthly`, opts)),
  });
}
