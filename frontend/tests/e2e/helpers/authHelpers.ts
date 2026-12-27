import { Page, expect } from "@playwright/test";

/**
 * Autentica un usuario en FinControl mediante el formulario de login y espera a
 * que la aplicación redirija al dashboard.
 *
 * - email / password: credenciales del usuario.
 * - Tras el envío exitoso, la app redirige a "/" (Dashboard) y se espera a que
 *   el heading "Dashboard" esté visible antes de continuar.
 */
export async function login(page: Page, email: string, password: string) {
  await page.goto("/login");
  await page.fill('input[name="email"]', email);
  await page.fill('input[name="password"]', password);
  await page.click('button[type="submit"]');
  await expect(page).toHaveURL("/");
  await expect(page.locator("h1")).toContainText("Dashboard");
}

/**
 * Cierra la sesión del usuario actual y espera a regresar a la página de login.
 */
export async function logout(page: Page) {
  await page.click('button:has-text("Cerrar sesión")');
  await expect(page).toHaveURL("/login");
}
