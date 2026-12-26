import { renderHook, act } from "@testing-library/react";
import { test, expect, beforeEach, afterEach } from "vitest";
import { useAuth } from "../useAuth";

beforeEach(() => {
  localStorage.removeItem("access_token");
  localStorage.removeItem("user");
});

afterEach(() => {
  localStorage.removeItem("access_token");
  localStorage.removeItem("user");
});

test("useAuth initializes with isAuthenticated=false when no token", () => {
  const { result } = renderHook(() => useAuth());
  expect(result.current.isAuthenticated).toBe(false);
  expect(result.current.user).toBeNull();
});

test("useAuth login stores token and user, then isAuthenticated is true", () => {
  const { result } = renderHook(() => useAuth());
  const user = { id: 1, email: "user@example.com", name: "User" };

  act(() => {
    result.current.login("access-token-123", user);
  });

  expect(result.current.isAuthenticated).toBe(true);
  expect(result.current.user).toEqual(user);
  expect(result.current.getUser()).toEqual(user);
  expect(localStorage.getItem("access_token")).toBe("access-token-123");
  expect(localStorage.getItem("user")).toBe(JSON.stringify(user));
});

test("useAuth logout clears token and user", () => {
  const { result } = renderHook(() => useAuth());

  act(() => {
    result.current.login("token", { id: 1, email: "a@b.com" });
  });
  expect(result.current.isAuthenticated).toBe(true);

  act(() => {
    result.current.logout();
  });

  expect(result.current.isAuthenticated).toBe(false);
  expect(result.current.user).toBeNull();
  expect(result.current.getUser()).toBeNull();
  expect(localStorage.getItem("access_token")).toBeNull();
  expect(localStorage.getItem("user")).toBeNull();
});
