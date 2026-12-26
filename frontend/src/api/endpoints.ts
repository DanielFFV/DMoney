/**
 * API endpoint constants.
 *
 * Paths are relative to the API base URL (VITE_API_URL). The FastAPI backend
 * mounts routers under /api/v1/{resource} (Task 2.3) and /api/v1/auth (Task 2.4).
 */

export const API_V1 = "/api/v1";

export const AUTH = {
  LOGIN: `${API_V1}/auth/login`,
  REFRESH: `${API_V1}/auth/refresh`,
  LOGOUT: `${API_V1}/auth/logout`,
  VERIFY: `${API_V1}/auth/verify`,
  ME: `${API_V1}/users/me`,
} as const;

export const INCOMES = `${API_V1}/incomes`;
export const EXPENSES = `${API_V1}/expenses`;
export const DEBTS = `${API_V1}/debts`;
export const INVESTMENTS = `${API_V1}/investments`;
export const BUDGETS = `${API_V1}/budgets`;
export const PAYSLIPS = `${API_V1}/payslips`;
export const BILLS = `${API_V1}/bills`;
export const CASH_FLOW = `${API_V1}/cash_flow`;
export const MONTH_CLOSE = `${API_V1}/month_close`;
