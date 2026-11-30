import { readFileSync } from "node:fs";
import { join } from "node:path";

import { describe, expect, test } from "vitest";

/**
 * Level picker copy (REVIEW-LEVEL-READINESS 一/二，2026-11-30 确认):
 * the year bands stay, the P-series comparison does not render.
 *
 * The P labels are borrowed names for internal calibration only — Alibaba publishes no
 * level-to-years table (SPEC-V2 §3.5), and candidates read P5/P6 with wildly different
 * expectations. Showing 「对照 P6」 implies a standard we do not have, so the UI must not
 * carry it. `benchmark` remains on the API type (the server still returns it; docs use
 * it), it just must not appear in rendered copy.
 */

const ROOT = join(__dirname, "..");
const read = (p: string) => readFileSync(join(ROOT, p), "utf8");

describe("level picker copy", () => {
  test("the picker never renders the P-series benchmark", () => {
    const flywheel = read("components/coach/CoachFlywheel.tsx");
    expect(flywheel).not.toMatch(/option\.benchmark/);
    expect(flywheel).not.toMatch(/对照\s*P/);
  });

  test("the year band stays next to the level label", () => {
    const flywheel = read("components/coach/CoachFlywheel.tsx");
    expect(flywheel).toMatch(/\{option\.years\}/);
  });
});
