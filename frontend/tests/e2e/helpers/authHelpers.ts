import { Page, expect } from "@playwright/test";

/**
 * Base URL de la API FastAPI (Task 2.4). Se sobrescribe con VITE_API_URL.
 */
const API_BASE = process.env.VITE_API_URL ?? "http://localhost:8000";

/**
 * Autentica un usuario obteniendo un token de acceso vía API (Task 2.4) y
 * guardándolo en localStorage, igual que hace el formulario de login.
 *
 * Flujo:
 *   1. POST /api/v1/auth/login  → access_token
 *   2. GET  /api/v1/users/me    → datos del usuario (Bearer token)
 *   3. Guarda access_token y user en localStorage
 *   4. Navega al dashboard y espera a que esté visible
 *
 * Esto evita usar el formulario de la UI en los tests E2E, tal como requiere
 * el brief ("login, obtener token, guardar en localStorage").
 */
export async function login(page: Page, email: string, password: string) {
  const loginRes = await page.request.post(`${API_BASE}/api/v1/auth/login`, {
    data: { email, password },
  });
  expect(loginRes.ok()).toBeTruthy();
  const { access_token } = await loginRes.json();

  const userRes = await page.request.get(`${API_BASE}/api/v1/users/me`, {
    headers: { Authorization: `Bearer ${access_token}` },
  });
  expect(userRes.ok()).toBeTruthy();
  const user = await userRes.json();

  await page.evaluate(
    ({ token, user }) => {
      localStorage.setItem("access_token", token);
      localStorage.setItem("user", JSON.stringify(user));
    },
    { token: access_token, user },
  );

  await page.goto("/");
  await expect(page.locator("h1")).toContainText("Dashboard");
}

/**
 * Cierra la sesión borrando el token y el usuario de localStorage.
 */
export async function logout(page: Page) {
  await page.evaluate(() => {
    localStorage.removeItem("access_token");
    localStorage.removeItem("user");
  });
  await page.goto("/login");
  await expect(page.locator("h1")).toContainText("Iniciar sesión");
}
