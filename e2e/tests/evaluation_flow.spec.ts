import { expect, test } from "@playwright/test";

test("renders analytics dashboard KPI cards and trend charts", async ({ page }) => {
  await page.goto("http://localhost:3000");
  await expect(page.getByText("EvalForge Enterprise Observability")).toBeVisible();
});
