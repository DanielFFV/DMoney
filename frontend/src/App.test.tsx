import { test, expect, beforeEach, afterEach } from "vitest";
import { render, screen } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { BrowserRouter } from "react-router-dom";
import type { ReactNode } from "react";
import App from "./App";
import { Login } from "./pages/Login";

const queryClient = new QueryClient();

function queryWrapper({ children }: { children: ReactNode }) {
  return (
    <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>
  );
}

function routerQueryWrapper({ children }: { children: ReactNode }) {
  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>{children}</BrowserRouter>
    </QueryClientProvider>
  );
}

beforeEach(() => {
  localStorage.setItem("access_token", "test-token");
  localStorage.setItem(
    "user",
    JSON.stringify({ id: 1, email: "test@example.com", name: "Test" }),
  );
});

afterEach(() => {
  localStorage.removeItem("access_token");
  localStorage.removeItem("user");
});

test("renders app title when authenticated", () => {
  render(<App />, { wrapper: queryWrapper });
  expect(screen.getByText(/fincontrol/i)).toBeInTheDocument();
});

test("Login renders form when not authenticated", () => {
  localStorage.removeItem("access_token");
  localStorage.removeItem("user");
  render(<Login />, { wrapper: routerQueryWrapper });
  expect(screen.getByText(/iniciar sesión/i)).toBeInTheDocument();
});
