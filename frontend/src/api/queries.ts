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

export const queryClient = new QueryClient();

async function get<TData>(url: string): Promise<TData> {
  const res = await apiClient.get<TData>(url);
  return res.data;
}

/** Ingresos del mes (year y month requeridos). */
export function useIncomes(opts?: { year?: number; month?: number }) {
  return useQuery({
    queryKey: ["incomes", opts],
    queryFn: async () => get<unknown[]>(INCOMES),
  });
}

/** Gastos del mes. */
export function useExpenses(opts?: { year?: number; month?: number }) {
  return useQuery({
    queryKey: ["expenses", opts],
    queryFn: async () => get<unknown[]>(EXPENSES),
  });
}

/** Deudas del usuario. */
export function useDebts() {
  return useQuery({
    queryKey: ["debts"],
    queryFn: async () => get<unknown[]>(DEBTS),
  });
}

/** Inversiones del usuario. */
export function useInvestments() {
  return useQuery({
    queryKey: ["investments"],
    queryFn: async () => get<unknown[]>(INVESTMENTS),
  });
}

/** Presupuestos del usuario. */
export function useBudgets() {
  return useQuery({
    queryKey: ["budgets"],
    queryFn: async () => get<unknown[]>(BUDGETS),
  });
}

/** Nóminas del usuario. */
export function usePayslips() {
  return useQuery({
    queryKey: ["payslips"],
    queryFn: async () => get<unknown[]>(PAYSLIPS),
  });
}

/** Facturas del usuario. */
export function useBills() {
  return useQuery({
    queryKey: ["bills"],
    queryFn: async () => get<unknown[]>(BILLS),
  });
}

/** Flujo de caja. */
export function useCashFlow() {
  return useQuery({
    queryKey: ["cashFlow"],
    queryFn: async () => get<unknown[]>(CASH_FLOW),
  });
}

/** Cierre de mes. */
export function useMonthClose() {
  return useQuery({
    queryKey: ["monthClose"],
    queryFn: async () => get<unknown[]>(MONTH_CLOSE),
  });
}
