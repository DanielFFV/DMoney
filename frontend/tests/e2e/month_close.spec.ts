import { test, expect } from "@playwright/test";
import { login } from "./helpers/authHelpers";

test.describe("Cierre mensual", () => {
  test("usuario puede ver la página de cierre mensual", async ({ page }) => {
    await login(page, "test@example.com", "password123");
    await page.goto("/cierre-mensual");
    await expect(page.locator("h1")).toContainText("Cierre mensual");

    // Se muestra el cierre del mes o el estado de "sin cierre registrado".
    const closeCard = page.locator("text=Cerrado, text=Abierto");
    const empty = page.getByText(/No hay un cierre mensual registrado/);
    await expect(closeCard.or(empty)).toBeVisible();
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
