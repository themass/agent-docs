// vitest runner — source-level structural guards, same idiom as
// tests/perf-budget.test.ts and tests/ads-placement.test.ts.
import { existsSync, readFileSync } from "node:fs";
import { join } from "node:path";

import { describe, expect, test } from "vitest";

import {
  ICON_SIZE,
  NARROW_COMPOSER_RESERVE_PX,
  VIEWPORT_PAD,
  clampPosition,
} from "@/lib/feedback/launcher-position";

/**
 * Phone-layout contract (375px-class viewports).
 *
 * These are structural assertions because what is being protected is a layout decision
 * no unit test here can execute: the pages are React components and there is no DOM
 * environment, while the failure ("a 12-column admin table cannot be read on a phone",
 * "the resume pane is squeezed to ~50px next to a 300px chat panel") is a rendering
 * outcome, not a value.
 *
 * What can be pinned instantly is the *cause*, and the cause is specific: a `<table>`
 * with no horizontally scrollable ancestor, and a split pane with no narrow-width
 * branch at all. Both regress by one line moving, and nothing else in the repo notices.
 *
 * The end-to-end half — a real 375px viewport reporting `scrollWidth` — lives in
 * `e2e/mobile.spec.ts`, because that is the only check that sees CSS applied.
 */

const ROOT = join(__dirname, "..");
const read = (p: string) => readFileSync(join(ROOT, p), "utf8");

/** Every `@media` / `@container` block whose prelude matches, brace-balanced. */
function atRuleBlocks(css: string, prelude: RegExp): string[] {
  const out: string[] = [];
  const re = /@(media|container)[^{]*\{/g;
  let m: RegExpExecArray | null;
  while ((m = re.exec(css))) {
    let depth = 1;
    let i = m.index + m[0].length;
    while (i < css.length && depth > 0) {
      if (css[i] === "{") depth += 1;
      else if (css[i] === "}") depth -= 1;
      i += 1;
    }
    if (prelude.test(m[0])) out.push(css.slice(m.index, i));
  }
  return out;
}

/** px value of a `(max-width: …)` prelude; null when the rule is not a max-width rule. */
function maxWidthOf(atRule: string): number | null {
  const m = atRule.match(/\(\s*max-width:\s*([0-9.]+)(rem|px)\s*\)/);
  if (!m) return null;
  return Number(m[1]) * (m[2] === "rem" ? 16 : 1);
}

/** Narrow-screen rules: wide enough to cover a 375px viewport. */
const narrowRules = (css: string) =>
  atRuleBlocks(css, /@(media|container)/).filter((b) => (maxWidthOf(b) ?? 0) >= 375);

describe("红线 1 · admin tables stay reachable at phone width", () => {
  const adminSources = [
    "app/admin/users/page.tsx",
    "app/admin/llm/page.tsx",
    "app/admin/redeem/page.tsx",
    "app/admin/feedback/page.tsx",
    "components/admin/SessionAuditPanels.tsx",
  ];

  test("every <table> in the admin surfaces sits inside a horizontally scrollable box", () => {
    for (const file of adminSources) {
      const src = read(file);
      const tables = [...src.matchAll(/<table\b/g)];
      expect(tables.length, `${file} was expected to contain tables`).toBeGreaterThan(0);
      for (const table of tables) {
        const wrapper = src.slice(0, table.index).lastIndexOf("overflow-x");
        expect(
          wrapper,
          `${file}: the <table> at offset ${table.index} has no overflow-x-* ancestor — ` +
            "at 375px the right-hand columns are unreachable",
        ).toBeGreaterThan(-1);
        // It has to be an *ancestor*: a closed `</div>` between the two means the
        // nearest scroll container is not the table's.
        expect(
          src.slice(wrapper, table.index),
          `${file}: the nearest overflow-x-* box closes before the <table>, so the table ` +
            "is still outside it",
        ).not.toMatch(/<\/div>/);
      }
    }
  });
});

describe("红线 2 · the split pane does not stay two columns on a phone", () => {
  const css = read("app/globals.css");
  const component = read("components/ui/ResizableSplitPane.tsx");

  test("the panes carry hook classes a narrow-width rule can select", () => {
    // Without the classes, whatever the stylesheet says about narrow widths is dead
    // code: nothing selects the split pane.
    expect(component).toMatch(/jc-split\b/);
    expect(component).toMatch(/jc-split-side\b/);
  });

  test("below tablet width the split stacks and the side pane stops being a fixed column", () => {
    const stacking = narrowRules(css).filter(
      (b) =>
        /\.jc-split\b[^{]*\{[^}]*flex-direction:\s*column/.test(b) && b.includes(".jc-split-side"),
    );
    expect(
      stacking.length,
      "no @media/@container rule with max-width >= 375px stacks .jc-split into one column " +
        "— at 375px the 300px minimum chat panel leaves the content ~50px wide",
    ).toBeGreaterThan(0);

    // The fixed pixel width must be released too, or the stacked pane is still a
    // 300-420px column inside a 375px viewport.
    expect(stacking.join("\n")).toMatch(/\.jc-split-side\b[^{]*\{[^}]*width:\s*(auto|100%|var)/);
  });

  test("wide screens still get the resizable pixel width", () => {
    // The narrow rules only *release* the width; if nothing claims it outside the media
    // query, the desktop pane has no width at all and the split collapses to the
    // sidebar's min-content. That is the regression this half of the contract exists for.
    const outside = css.split("@media (max-width: 47.9375rem)")[0];
    expect(
      outside,
      "no rule outside the narrow media query applies --jc-split-width, so the desktop " +
        "split pane has no width",
    ).toMatch(/\.jc-split-side\s*\{[^}]*width:\s*var\(--jc-split-width/);
    // And the component still has to hand that property over.
    expect(component).toMatch(/--jc-split-width/);
  });

  test("the pointer-drag separator is not offered on touch-sized screens", () => {
    // A drag handle cannot be operated by a finger; leaving it in the stacked layout
    // advertises a resize that does nothing.
    const blocks = narrowRules(css).filter((b) => b.includes('[role="separator"]'));
    expect(
      blocks.join("\n"),
      'the drag separator is never disabled on narrow screens — it is inert to touch',
    ).toMatch(/\[role="separator"\][^{]*\{[^}]*display:\s*none/);
  });

  test("the collapsed rail keeps a usable shape once stacked", () => {
    // 44px tall across the full width is a bar, not a strip; the vertical writing mode
    // that makes the desktop strip work would clip this label away.
    const blocks = narrowRules(css).filter((b) => b.includes(".agent-rail-collapsed"));
    expect(blocks.length, "the collapsed rail is never restyled for narrow screens").toBeGreaterThan(0);
    const block = blocks.join("\n");
    expect(block).toMatch(/\.agent-rail-collapsed\b[^{]*\{[^}]*width:\s*100%/);
    expect(block).toMatch(/writing-mode:\s*horizontal-tb/);
  });
});

describe("红线 4 · admin filter rows and the session rail fit 375px", () => {
  /** Every `<form … className="…">` in a file, with its className. */
  const formsIn = (file: string) =>
    [...read(file).matchAll(/<form\b[^>]*?className="([^"]*)"/g)].map((m) => m[1]);

  test("a filter form is allowed to wrap onto a second row", () => {
    // Fixed-width inputs (`w-32`, `w-64`) add up past 375px; without wrapping the submit
    // button is pushed off-screen and the filter cannot be applied at all.
    const files = [
      "app/admin/sessions/page.tsx",
      "app/admin/users/page.tsx",
      "app/admin/llm/page.tsx",
      "app/admin/redeem/page.tsx",
    ];
    for (const file of files) {
      for (const cls of formsIn(file)) {
        if (!cls.includes("flex")) continue;
        // A form that is already a column at narrow width (`flex-col … sm:flex-row`)
        // has no row to overflow, so it is exempt; the ones at risk are the row forms.
        if (/(^|\s)flex-col(\s|$)/.test(cls) && !/\sflex-row(\s|$)/.test(cls)) continue;
        expect(cls, `${file}: filter form cannot wrap: "${cls}"`).toContain("flex-wrap");
      }
    }
  });

  test("the session list is a full-width row, not a fixed 18rem column, below md", () => {
    const src = read("app/admin/sessions/page.tsx");
    expect(
      src,
      "the session list row never switches to a stacked layout",
    ).toMatch(/flex min-h-0 flex-1 flex-col md:flex-row/);
    expect(
      src,
      "the session aside keeps a fixed w-72 with no narrow-screen escape",
    ).toMatch(/<aside className="[^"]*w-full[^"]*md:w-72/);
  });

  test("each admin table declares a minimum width, so the scroll box has something to scroll", () => {
    // overflow-x-auto on its own is decoration: a `w-full` table with 8 columns just
    // squeezes and wraps its cells instead of scrolling.
    for (const file of [
      "app/admin/users/page.tsx",
      "app/admin/llm/page.tsx",
      "app/admin/redeem/page.tsx",
      "app/admin/feedback/page.tsx",
    ]) {
      const src = read(file);
      for (const table of [...src.matchAll(/<table\b[^>]*className="([^"]*)"/g)]) {
        expect(
          table[1],
          `${file}: table has no min-w-* so columns collapse instead of scrolling`,
        ).toMatch(/min-w-\[/);
      }
    }
  });
});

describe("group 3 · fixed-column grids and the phone-wide board", () => {
  test("no score grid is five columns at phone width", () => {
    // `grid-cols-5` gives each of five score tiles ~66px at 375px: the labels
    // ("内容完整度") wrap to three lines and the numbers stop lining up.
    const file = "app/mock-reports/[id]/page.tsx";
    const src = read(file);
    const bare = [...src.matchAll(/className="([^"]*)"/g)]
      .map((m) => m[1])
      .filter(
        (cls) =>
          /(^|\s)grid-cols-[3-9](\s|$)/.test(cls) && !/(^|\s)(sm|md|lg):grid-cols-/.test(cls),
      );
    expect(bare, `${file}: a grid keeps 5 columns down to 375px`).toEqual([]);
    // Each of the two score rows has to keep five columns *somewhere*, or the guard
    // above would be satisfied by simply deleting the layout.
    const fiveCol = src.match(/(^|\s)(sm:)?grid-cols-5/g) ?? [];
    expect(fiveCol.length, `${file}: both score rows lost their five-column layout`).toBe(2);
    expect(fiveCol.every((c) => c.includes("sm:grid-cols-5")), `${file}: a 5-column row survives`).toBe(true);
  });

  test("the profile stat row degrades below sm instead of splitting into thirds", () => {
    const src = read("components/profile/ProfileOverview.tsx");
    expect(
      src,
      "the three stat cards keep three columns at 375px, which crushes the labels",
    ).toMatch(/grid shrink-0 grid-cols-1[^"]*sm:grid-cols-3/);
  });

  test("the application board is one full-width column on a phone, a rail on wider screens", () => {
    const src = read("app/applications/page.tsx");
    // Nested scroll containers (the board scrolls sideways, each column scrolls
    // vertically) are unusable with a thumb: the swipe that pans the board is the same
    // gesture that scrolls the column.
    expect(src, "the board never switches to a stacked layout").toMatch(
      /flex flex-col[^"]*gap-3[^"]*sm:flex-row/,
    );
    expect(src, "board columns stay at a fixed 240px with no full-width mode").toMatch(
      /className="card flex w-full shrink-0 flex-col overflow-hidden sm:w-\[240px\]"/,
    );
    expect(src, "a board column keeps its own vertical scrollbar on a phone").toMatch(
      /max-h-none[^"]*sm:max-h-\[60vh\]/,
    );
  });

  test("the floating feedback button keeps clear of the agent composer on a phone", () => {
    // The desktop reserve was measured against a one-row composer. On a phone the
    // composer's actions wrap, so the same reserve lands the button on top of the input.
    const launcher = read("components/feedback/FeedbackLauncher.tsx");
    const helper = read("lib/feedback/launcher-position.ts");
    // The maths has to live outside the component or nothing can exercise it.
    expect(launcher).toMatch(/from "@\/lib\/feedback\/launcher-position"/);
    expect(launcher).not.toMatch(/^function clamp/m);

    const phone = { innerWidth: 375, innerHeight: 667 };
    const parked = clampPosition({ x: 300, y: 620 }, phone);
    expect(
      parked.y + ICON_SIZE,
      "the button is allowed to sit over the composer band on a phone",
    ).toBeLessThanOrEqual(667 - NARROW_COMPOSER_RESERVE_PX);

    const desktop = clampPosition({ x: 1200, y: 700 }, { innerWidth: 1280, innerHeight: 720 });
    expect(desktop.y + ICON_SIZE).toBeLessThanOrEqual(720 - VIEWPORT_PAD);
    // Never off-screen horizontally, at any width.
    expect(clampPosition({ x: 9999, y: 10 }, phone).x + ICON_SIZE).toBeLessThanOrEqual(375);
  });
});

describe("红线 3 · a 375px viewport exists in the e2e matrix", () => {
  test("playwright defines a narrow project that does not reuse the desktop session", () => {
    const config = read("playwright.config.ts");
    expect(config).toMatch(/name:\s*["']mobile["']/);
    expect(config).toMatch(/width:\s*375/);
    // The existing specs are login-driven and expensive; a second project would run
    // every one of them a second time. Scoping by file keeps the matrix honest.
    expect(config).toMatch(/testMatch/);
    expect(config).toMatch(/testIgnore/);
    // The desktop run logs in once and shares that session; inheriting it here would
    // quietly turn four public-page checks into four authenticated ones.
    expect(config).toMatch(/storageState:\s*undefined/);
  });

  test("the mobile spec checks horizontal overflow on public pages, signed out", () => {
    const spec = "e2e/mobile.spec.ts";
    expect(existsSync(join(ROOT, spec)), `${spec} is missing`).toBe(true);
    const src = read(spec);
    for (const path of ["/", "/auth/login", "/bank", "/guides"]) {
      expect(src, `${spec} does not check ${path}`).toContain(`"${path}"`);
    }
    expect(src).toMatch(/scrollWidth/);
    // Signed out on purpose: the public surfaces must hold before any account exists,
    // and the run must not depend on JC_E2E_PASSWORD. The opt-out is in the project
    // definition; here it is the absence of any login driving.
    expect(src).not.toMatch(/\blogin\(/);
    expect(src).not.toMatch(/JC_E2E_PASSWORD/);
  });
});
