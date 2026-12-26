import { renderHook, waitFor } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { AxiosResponse } from "axios";
import { test, expect, beforeEach, vi } from "vitest";
import type { ReactNode } from "react";
import { useIncomes, useExpenses, useDebts } from "../queries";
import { apiClient } from "../client";

vi.mock("../client", () => ({
  apiClient: { get: vi.fn(), post: vi.fn() },
}));

const queryClient = new QueryClient();

function wrapper({ children }: { children: ReactNode }) {
  return (
    <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>
  );
}

beforeEach(() => {
  vi.mocked(apiClient.get).mockReset();
});

test("useIncomes fetches incomes from the API", async () => {
  const incomes = [{ id: 1, amount: 100000, category: "salario" }];
  vi.mocked(apiClient.get).mockResolvedValue({ data: incomes } as AxiosResponse<
    unknown[]
  >);

  const { result } = renderHook(() => useIncomes(), { wrapper });

  await waitFor(() => expect(result.current.isSuccess).toBe(true));

  expect(result.current.data).toEqual(incomes);
  expect(apiClient.get).toHaveBeenCalledWith("/api/v1/incomes/monthly");
});

test("useExpenses returns expenses data once resolved", async () => {
  const expenses = [{ id: 2, amount: 40000, category: "comida" }];
  vi.mocked(apiClient.get).mockResolvedValue({
    data: expenses,
  } as AxiosResponse<unknown[]>);

  const { result } = renderHook(() => useExpenses(), { wrapper });

  await waitFor(() => expect(result.current.isSuccess).toBe(true));

  expect(result.current.data).toEqual(expenses);
  expect(apiClient.get).toHaveBeenCalledWith("/api/v1/expenses/monthly");
});

test("useDebts reflects loading then success state", async () => {
  const debts = [{ id: 3, amount: 500000 }];
  vi.mocked(apiClient.get).mockResolvedValue({ data: debts } as AxiosResponse<
    unknown[]
  >);

  const { result } = renderHook(() => useDebts(), { wrapper });

  expect(result.current.isLoading).toBe(true);

  await waitFor(() => expect(result.current.isSuccess).toBe(true));

  expect(result.current.data).toEqual(debts);
});
