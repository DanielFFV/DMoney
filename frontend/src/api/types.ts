/**
 * Tipos de respuesta de la API del backend.
 *
 * Se definen interfaces explícitas para evitar usar aserciones `as` en línea
 * en los componentes. Los hooks de api/queries ya devuelven estos tipos, así
 * que las páginas pueden consumir `data` directamente sin cast.
 */

export type StatCardVariant =
  "green" | "red" | "blue" | "orange" | "purple" | "indigo";

export interface Income {
  id: number;
  amount: number;
  category: string;
  description: string;
  source: string;
  received_at: string;
}

export interface Expense {
  id: number;
  amount: number;
  category: string;
  description: string;
  merchant: string | null;
  spent_at: string;
}

export interface Debt {
  id: number;
  current_balance: number;
}

export interface Investment {
  id: number;
  current_value: number;
}

export interface Budget {
  id: number;
  category: string;
  subcategory: string | null;
  allocated_amount: number;
  spent_amount: number;
  alert_threshold_pct: number;
  alert_triggered: boolean;
  period_start: string;
  period_end: string;
}

export interface CashFlow {
  amount: number;
  running_balance: number;
}

export interface MonthClose {
  period_start: string;
  period_end: string;
  total_income: number;
  total_expenses: number;
  net_savings: number;
  net_worth: number;
  savings_rate: number;
  total_debt_balance: number;
  total_investment_value: number;
  debt_paid_this_month: number;
  is_closed: boolean;
}
