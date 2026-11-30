import { existsSync } from "node:fs";

import { defineConfig, devices } from "@playwright/test";

/**
 * End-to-end checks against a running deployment.
 *
 * BASE_URL points at whatever is being verified: the local dev stack, or the
 * production site behind a tunnel. These tests log in with a real account, so
 * they must never run against a database whose data matters without saying so.
 */
export default defineConfig({
  testDir: "./e2e",
  globalSetup: "./e2e/global-setup.ts",
  timeout: 180_000,
  expect: { timeout: 20_000 },
  fullyParallel: false,
  workers: 1,
  retries: 0,
  reporter: [["list"], ["html", { open: "never", outputFolder: "e2e-report" }]],
  use: {
    baseURL: process.env.JC_BASE_URL ?? "http://127.0.0.1:3001",
    // Set by global-setup. Missing when a run has no credentials, in which case
    // the auth-dependent tests skip rather than silently starting signed out.
    storageState: existsSync("e2e/.auth/state.json") ? "e2e/.auth/state.json" : undefined,
    trace: "retain-on-failure",
    screenshot: "only-on-failure",
    video: "retain-on-failure",
    actionTimeout: 30_000,
  },
  projects: [
    {
      name: "chromium",
      use: { ...devices["Desktop Chrome"] },
      // The phone checks are scoped to their own projects below. Without this, every
      // login-driven spec would run a second time at 375px — double the wall clock, and
      // a hard failure on any machine that has no JC_E2E_PASSWORD.
      testIgnore: ["mobile.spec.ts", "mobile-auth.spec.ts"],
    },
    {
      name: "mobile",
      // 375px is the width the phone-layout audit measured against. The viewport is
      // spelled out rather than trusted to a descriptor: Playwright's own `iPhone SE`
      // entry is 320px here, and the 375px one is `iPhone SE (3rd gen)` — a name is a
      // poor place to pin the number a contract is written in.
      use: {
        ...devices["iPhone SE (3rd gen)"],
        viewport: { width: 375, height: 667 },
        // Signed out on purpose; see e2e/mobile.spec.ts.
        storageState: undefined,
      },
      testMatch: "mobile.spec.ts",
    },
    {
      name: "mobile-auth",
      // The two phone surfaces that only exist behind an account — the interview bar and the
      // collapsed agent rail. Kept apart from `mobile` on purpose: that project is signed out by
      // contract (see e2e/mobile.spec.ts), and mixing an authenticated run into it would make the
      // public-page checks depend on credentials they do not need.
      //
      // storageState is inherited from the top-level `use`, i.e. whatever global-setup wrote.
      // With no JC_E2E_PASSWORD there is no state file, and the spec skips rather than failing.
      use: {
        ...devices["iPhone SE (3rd gen)"],
        viewport: { width: 375, height: 667 },
      },
      testMatch: "mobile-auth.spec.ts",
    },
  ],
});
