import { test, expect } from "@playwright/test";
import { login } from "./helpers/authHelpers";

test.describe("Avalancha de deudas", () => {
  test("usuario puede navegar a deudas y ver el listado (requisito previo a la avalancha)", async ({
    page,
  }) => {
    await login(page, "test@example.com", "password123");
    await page.goto("/deudas");
    await expect(page.locator("h1")).toContainText("Deudas");

    // La página renderiza la tabla de deudas o el estado vacío.
    const table = page.locator("table");
    const empty = page.getByText("No hay deudas registradas.");
    await expect(table.or(empty)).toBeVisible();
  });

  test("usuario puede ver las deudas con sus saldos para priorizar por avalancha", async ({
    page,
  }) => {
    await login(page, "test@example.com", "password123");
    await page.goto("/deudas");
    await expect(page.locator("h1")).toContainText("Deudas");

    // Si hay deudas, se muestra la tabla con al menos una fila y su saldo.
    const rows = page.locator("table tbody tr");
    if ((await rows.count()) > 0) {
      await expect(rows.first()).toBeVisible();
      await expect(rows.first().locator("td").first()).toContain(/\d/);
    }
  });
});
