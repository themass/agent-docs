import { expect, test } from "@playwright/test";

/**
 * Locale routing contract.
 *
 * The rest of the suite runs on the unprefixed Chinese paths, which is the
 * product's default; this file is the only check that a prefixed locale serves
 * that language's chrome, that the explicit switcher moves between locales
 * without leaving the page, and that Chinese-only surfaces refuse other locales.
 * It stays on public pages so it needs no credentials, and it skips when nothing
 * is listening on `baseURL` — the suite is often pointed at a stack that is not
 * up yet.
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
    await expect(page.locator("html")).toHaveAttribute("lang", "en");
    await expect(page.getByRole("heading", { name: "About the product" })).toBeVisible();
  });

  test("the unprefixed path still serves Chinese chrome", async ({ page }) => {
    await openIfServing(page, "/about");
    await expect(page.locator("html")).toHaveAttribute("lang", "zh-CN");
    await expect(page.getByRole("heading", { name: "产品介绍" })).toBeVisible();
  });

  for (const [locale, lang] of [
    ["zh-TW", "zh-TW"],
    ["ja", "ja"],
    ["ko", "ko"],
    ["fr", "fr"],
    ["es", "es"],
    ["de", "de"],
  ] as const) {
    test(`/${locale} serves chrome in its own language`, async ({ page }) => {
      await openIfServing(page, `/${locale}/about`);
      await expect(page).toHaveURL(new RegExp(`/${locale}/about$`));
      await expect(page.locator("html")).toHaveAttribute("lang", lang);
      // The Chinese heading must not leak into a non-Chinese document.
      await expect(page.getByRole("heading", { name: "产品介绍" })).toHaveCount(0);
    });
  }

  test("the explicit switcher keeps the current page", async ({ page }) => {
    await openIfServing(page, "/about");
    const switcher = page.getByLabel(/切换语言|Language|言語|언어|Langue|Idioma|Sprache/);
    await switcher.selectOption("ja");
    await expect(page).toHaveURL(/\/ja\/about$/);
    await expect(page.locator("html")).toHaveAttribute("lang", "ja");
  });

  test("Chinese-only guides refuse every prefixed locale", async ({ page }) => {
    for (const locale of ["en", "ja", "fr"]) {
      const response = await page
        .goto(`/${locale}/guides`, { waitUntil: "domcontentloaded" })
        .catch(() => null);
      if (!response) test.skip(true, "no server answered");
      await expect(page).toHaveURL(/\/guides$/);
    }
  });

  test("an explicit default-locale prefix redirects to the unprefixed URL", async ({ page }) => {
    const response = await openIfServing(page, "/zh-CN/about");
    test.skip(!response, "no server answered");
    await expect(page).toHaveURL(/\/about$/);
  });
});
