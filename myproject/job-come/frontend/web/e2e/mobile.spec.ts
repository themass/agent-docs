import { expect, test } from "@playwright/test";

/**
 * Public pages must not scroll sideways at 375px.
 *
 * This is the only check in the repo that sees the CSS actually applied: the vitest
 * guards in `tests/mobile-layout.test.ts` assert the *structure* (a table has a scroll
 * box, the split pane has a stacking rule), and structure can be present and still
 * fail to render. Here there is nothing to interpret — a document wider than the
 * viewport is a page a phone user cannot read, and they experience it as content
 * getting cut off, not as a lint error.
 *
 * Deliberately signed out, and deliberately only public routes. The existing specs are
 * login-driven and need credentials from the environment; a second project that re-ran
 * all of them would double the cost of every suite and would fail outright on any
 * machine that has none. The public surfaces are also the right first place to check:
 * they are what a visitor sees before deciding whether an account is worth creating.
 *
 * Run against a local stack:
 *   npm run build && npm run start          # serves 127.0.0.1:3001
 *   npx playwright test --project=mobile
 * or point it anywhere: `JC_BASE_URL=https://… npx playwright test --project=mobile`.
 */

const PUBLIC_PATHS = ["/", "/auth/login", "/bank", "/guides"];

/** The document's own horizontal extent, and what sticks out of the viewport. */
async function overflowReport(page: import("@playwright/test").Page) {
  return page.evaluate(() => {
    const doc = document.documentElement;
    const offenders: { selector: string; width: number }[] = [];
    for (const el of Array.from(document.querySelectorAll("body *"))) {
      const rect = el.getBoundingClientRect();
      // Only leaf-most offenders: a wide ancestor makes every descendant look wide, and
      // the ancestor is the thing to fix.
      if (rect.right <= doc.clientWidth + 1) continue;
      const parentOverflows = el.parentElement
        ? el.parentElement.getBoundingClientRect().right > doc.clientWidth + 1
        : false;
      if (parentOverflows) continue;
      offenders.push({
        selector:
          el.tagName.toLowerCase() +
          (el.id ? `#${el.id}` : "") +
          (typeof el.className === "string" && el.className
            ? `.${el.className.trim().split(/\s+/).slice(0, 3).join(".")}`
            : ""),
        width: Math.round(rect.right),
      });
    }
    return {
      scrollWidth: Math.max(doc.scrollWidth, document.body?.scrollWidth ?? 0),
      clientWidth: doc.clientWidth,
      offenders: offenders.sort((a, b) => b.width - a.width).slice(0, 5),
    };
  });
}

test.describe("phone width · no horizontal overflow", () => {
  for (const path of PUBLIC_PATHS) {
    test(`${path} fits 375px`, async ({ page }) => {
      // No storageState: these are the signed-out surfaces, so a stale desktop session
      // must not leak in and quietly change which page is being measured.
      await page.goto(path, { waitUntil: "domcontentloaded" });
      // Ads and the consent banner mount after hydration, and an ad slot is exactly the
      // kind of element that overflows a phone.
      await page.waitForLoadState("networkidle").catch(() => undefined);
      await page.waitForTimeout(500);

      const report = await overflowReport(page);
      expect(
        report.offenders,
        `${path} pushes past the viewport: ${JSON.stringify(report)}`,
      ).toEqual([]);
      expect(
        report.scrollWidth,
        `${path} scrolls sideways at 375px: ${JSON.stringify(report)}`,
      ).toBeLessThanOrEqual(report.clientWidth);
    });
  }
});
