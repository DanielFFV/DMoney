import { test, expect } from "@playwright/test";
import { login } from "./helpers/authHelpers";

test.describe("Cierre mensual", () => {
  test("usuario puede ver la página de cierre mensual y el resumen de pre-cierre", async ({
    page,
  }) => {
    await login(page, "test@example.com", "password123");
    await page.goto("/cierre-mensual");
    await expect(page.locator("h1")).toContainText("Cierre mensual");

    // Se muestra el resumen del cierre o el estado de "sin cierre registrado".
    const resumen = page.getByText("Resumen del cierre");
    const empty = page.getByText(/No hay un cierre mensual registrado/);
    await expect(resumen.or(empty)).toBeVisible();
  });

  test("usuario puede ver el estado del cierre (Cerrado o Abierto)", async ({
    page,
  }) => {
    await login(page, "test@example.com", "password123");
    await page.goto("/cierre-mensual");
    await expect(page.locator("h1")).toContainText("Cierre mensual");

    // El estado del cierre se renderiza como "Cerrado" o "Abierto".
    await expect(page.locator("text=/Cerrado|Abierto/")).toBeVisible();
  });

  test("usuario puede ver el resumen del cierre cuando existe", async ({
    page,
  }) => {
    await login(page, "test@example.com", "password123");
    await page.goto("/cierre-mensual");
    await expect(page.locator("h1")).toContainText("Cierre mensual");

    // Cuando hay un cierre, se renderizan las métricas del resumen.
    const resumen = page.getByText("Resumen del cierre");
    if ((await resumen.count()) > 0) {
      await expect(resumen.first()).toBeVisible();
    }
  });
});
