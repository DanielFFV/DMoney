import { test, expect } from "@playwright/test";
import { login } from "./helpers/authHelpers";

test.describe("Autenticación (login)", () => {
  test("usuario puede iniciar sesión con credenciales válidas", async ({
    page,
  }) => {
    await login(page, "test@example.com", "password123");
    await expect(page).toHaveURL("/");
    await expect(page.locator("h1")).toContainText("Dashboard");
  });

  test("usuario no puede iniciar sesión con credenciales inválidas", async ({
    page,
  }) => {
    await page.goto("/login");
    await page.fill('input[name="email"]', "test@example.com");
    await page.fill('input[name="password"]', "wrongpassword");
    await page.click('button[type="submit"]');
    await expect(page).toHaveURL("/login");
    await expect(page.getByText(/Credenciales inválidas/)).toBeVisible();
  });

  test("usuario no autenticado no puede acceder a rutas protegidas", async ({
    page,
  }) => {
    await page.goto("/deudas");
    await expect(page).toHaveURL("/login");
  });
});
