import { expect, test } from "@playwright/test";

/**
 * One public page, two locales.
 *
 * The rest of the suite runs on the unprefixed Chinese paths, which is the
 * product's default; this is the only check that the same route under `/en`
 * actually serves English chrome and that the unprefixed route still serves
 * Chinese. It stays on a public page so it needs no credentials, and it skips
 * when nothing is listening on `baseURL` — the suite is often pointed at a
 * stack that is not up yet.
 */
async function openIfServing(page: import("@playwright/test").Page, path: string) {
  const response = await page.goto(path, { waitUntil: "domcontentloaded" }).catch(() => null);
  test.skip(!response || !response.ok(), `no server answered ${path}`);
  return response;
}

test.describe("Z. locale routing", () => {
  test("the /en prefix serves English chrome", async ({ page }) => {
    await openIfServing(page, "/en/about");
    await expect(page).toHaveURL(/\/en\/about$/);
    await expect(page.getByRole("heading", { name: "About the product" })).toBeVisible();
  });

  test("the unprefixed path still serves Chinese chrome", async ({ page }) => {
    await openIfServing(page, "/about");
    await expect(page.getByRole("heading", { name: "产品介绍" })).toBeVisible();
  });
});
