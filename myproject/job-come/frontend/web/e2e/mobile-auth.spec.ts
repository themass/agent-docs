import { expect, test, type Page } from "@playwright/test";

import { HAS_CREDENTIALS, login } from "./helpers";

/**
 * The two phone surfaces that only exist behind an account, measured at 375px.
 *
 * `e2e/mobile.spec.ts` is deliberately signed out, which is right for the public pages but means
 * it can never see the interview bar or the collapsed agent rail — both are rendered inside the
 * workbench. `REMAINING-WORK` §七 keeps 「面试条与按钮只做了桌面版」 open precisely because
 * nothing had measured them; the vitest guards in `tests/mobile-layout.test.ts` pin the structure
 * (a wrapping group per row, `min-height: 2.75rem`) and this file is what proves the structure
 * actually renders that way.
 *
 * The numbers asserted are the phone contract, not the desktop one:
 *   - nothing in the bar sticks out past the viewport, and the bar itself does not scroll sideways;
 *   - every button in it is at least 44px tall — `.btn-sm` is 28px, which is a cursor target;
 *   - the collapsed rail is a wide low bar, not the 44px vertical strip it is on a desktop.
 *
 * Skips are honest by design: without `JC_E2E_PASSWORD` there is no session to measure, and the
 * server may refuse to open an interview for a profile it cannot judge. A skip says "not
 * measured"; a pass says it was.
 */

const TOUCH_MIN_PX = 44;

type ProfileWithJob = { id: string; jobId?: string };

async function profileWithJob(page: Page): Promise<ProfileWithJob | undefined> {
  const res = await page.request.get(new URL("/api/v1/profiles", page.url()).toString());
  if (res.status() >= 400) return undefined;
  const data = await res.json();
  const list = Array.isArray(data) ? data : (data.profiles ?? []);
  const profile = list.find((p: { status?: string }) => p.status === "confirmed") ?? list[0];
  if (!profile) return undefined;

  const jobsRes = await page.request.get(
    new URL(`/api/v1/jobs/profiles/${profile.id}`, page.url()).toString(),
  );
  if (jobsRes.status() !== 200) return { id: profile.id };
  const jobs = await jobsRes.json();
  const arr = Array.isArray(jobs) ? jobs : (jobs.jobs ?? []);
  return { id: profile.id, jobId: arr[0]?.id };
}

/**
 * Open an interview against a job so `/coach-agent?job_id=…` restores it and renders the bar.
 *
 * The page only picks a session up when it has both a profile and a job (`CoachFlywheel`'s
 * restore effect returns early without `job_id`), so a jobless warmup round cannot be measured
 * here. `level` is passed rather than inferred so the server does not refuse the round for a
 * profile it has too little experience to judge.
 */
async function openInterview(page: Page, profile: ProfileWithJob): Promise<string | undefined> {
  if (!profile.jobId) return undefined;
  const res = await page.request.post(
    new URL("/api/v1/coach/mock/sessions", page.url()).toString(),
    {
      data: {
        profile_id: profile.id,
        mode: "target",
        job_id: profile.jobId,
        kind: "full",
        style: "standard",
        level: "mid",
      },
    },
  );
  if (res.status() >= 400) return undefined;
  const session = await res.json();
  return session.id ?? session.mock_session_id;
}

async function finish(page: Page, sessionId: string): Promise<void> {
  // Leave the account as it was found: an open round would be picked up by the next run — and by
  // the person using this account.
  await page.request
    .post(new URL(`/api/v1/coach/mock/sessions/${sessionId}/complete`, page.url()).toString(), {
      data: {},
    })
    .catch(() => undefined);
}

test.describe("phone width · authenticated surfaces", () => {
  test.beforeEach(async ({ page }) => {
    test.skip(!HAS_CREDENTIALS, "需要 JC_E2E_PASSWORD 才能跑登录用例");
    await login(page);
  });

  test("the interview bar fits 375px and its buttons are thumb-sized", async ({ page }) => {
    const profile = await profileWithJob(page);
    test.skip(!profile, "没有可用档案");
    const sessionId = await openInterview(page, profile!);
    test.skip(!sessionId, "服务端不让这个档案开局，拿不到进行中的面试");

    try {
      await page.goto(`/coach-agent?job_id=${profile!.jobId}`, { waitUntil: "domcontentloaded" });
      const bar = page.locator(".jc-mock-bar").first();
      await expect(bar, "/coach-agent 没有渲染面试条").toBeVisible({ timeout: 30_000 });

      const doc = await page.evaluate(() => ({
        clientWidth: document.documentElement.clientWidth,
        scrollWidth: Math.max(
          document.documentElement.scrollWidth,
          document.body?.scrollWidth ?? 0,
        ),
      }));
      expect(
        doc.scrollWidth,
        `页面在 375px 横向滚动：${JSON.stringify(doc)}`,
      ).toBeLessThanOrEqual(doc.clientWidth);

      const report = await bar.evaluate((el) => {
        const clamp = (n: number) => Math.round(n);
        const self = el.getBoundingClientRect();
        const actions = el.querySelector(".jc-mock-bar-actions");
        const status = el.querySelector(".jc-mock-bar-status");
        return {
          bar: { right: clamp(self.right), height: clamp(self.height) },
          clientWidth: document.documentElement.clientWidth,
          // The bar is inside a scrollable pane: its own scrollWidth is what tells whether the
          // row overflowed into something the bar has to scroll, which a finger cannot do here.
          barScrollWidth: el.scrollWidth,
          statusWidth: status ? clamp(status.getBoundingClientRect().width) : 0,
          actionsWidth: actions ? clamp(actions.getBoundingClientRect().width) : 0,
          buttons: Array.from(
            el.querySelectorAll<HTMLButtonElement>(".jc-mock-bar-actions .btn"),
          ).map((btn) => {
            const r = btn.getBoundingClientRect();
            return {
              label: (btn.textContent ?? "").trim(),
              height: clamp(r.height),
              right: clamp(r.right),
              top: clamp(r.top),
            };
          }),
        };
      });

      expect(
        report.buttons.length,
        "面试条里没有跳过/换题/结束按钮，测不到触控目标",
      ).toBeGreaterThan(0);

      // 结束面试 is the only way out of a running interview, so it has to be among the
      // measured buttons — not dropped off the right edge of a row that ran out of room.
      const labels = report.buttons.map((b) => b.label);
      expect(
        labels.some((l) => l.includes("结束面试")),
        `面试条缺少结束入口，实测按钮：${JSON.stringify(labels)}`,
      ).toBe(true);

      for (const btn of report.buttons) {
        expect(
          btn.height,
          `「${btn.label}」高 ${btn.height}px，低于 ${TOUCH_MIN_PX}px 触控下限：${JSON.stringify(report)}`,
        ).toBeGreaterThanOrEqual(TOUCH_MIN_PX);
        expect(
          btn.right,
          `「${btn.label}」右边缘在 ${btn.right}px，超出视口 ${report.clientWidth}px：${JSON.stringify(report)}`,
        ).toBeLessThanOrEqual(report.clientWidth + 1);
      }

      // The counter row and the control row are separate rows: that is what keeps
      // 「第 3 / 20 题 · 经历深挖 · 已用 12:40」 readable instead of interleaved with buttons.
      expect(report.statusWidth, "状态行没有占满一行").toBeGreaterThan(report.clientWidth * 0.6);
      expect(report.actionsWidth, "按钮行没有占满一行").toBeGreaterThan(report.clientWidth * 0.6);
      expect(
        report.barScrollWidth,
        `面试条自身横向溢出：${JSON.stringify(report)}`,
      ).toBeLessThanOrEqual(report.clientWidth + 1);
    } finally {
      if (sessionId) await finish(page, sessionId);
    }
  });

  test("the collapsed agent rail is a full-width bar, not a 44px strip", async ({ page }) => {
    await page.goto("/resume-agent", { waitUntil: "domcontentloaded" });
    await page.waitForLoadState("networkidle").catch(() => undefined);

    const collapseBtn = page.getByTitle(/收起舟卡/).first();
    test.skip((await collapseBtn.count()) === 0, "当前版面没有收起入口");

    await collapseBtn.click();
    const rail = page.getByRole("button", { name: /展开舟卡/ }).first();
    await expect(rail, "收起后没有出现折叠态控件").toBeVisible({ timeout: 10_000 });

    const box = await rail.boundingBox();
    const doc = await page.evaluate(() => document.documentElement.clientWidth);
    expect(box, "折叠态不可测量").toBeTruthy();

    // The desktop contract (c-rail.spec.ts) is width ≤ 60. On a phone it has to be the opposite:
    // a bar across the panel. Anything narrower and the label is clipped away.
    expect(
      box!.width,
      `折叠态宽 ${box!.width}px（视口 ${doc}px）：手机上是 44px 竖条，不是横条`,
    ).toBeGreaterThanOrEqual(doc * 0.9);
    expect(box!.height, `折叠态高 ${box!.height}px，低于触控下限`).toBeGreaterThanOrEqual(
      TOUCH_MIN_PX,
    );
    // And it must not have stretched down the stacked column: `h-full` plus
    // `flex-shrink: 0` would turn the bar into a panel and push the composer below the fold.
    expect(
      box!.height,
      `折叠态高 ${box!.height}px：竖条的高度规则在手机上没有释放`,
    ).toBeLessThanOrEqual(160);

    // The label has to be readable horizontally, so the check is that it is wide-ish text: a
    // vertical writing mode keeps the label's box taller than it is wide.
    const label = await rail.locator(".agent-rail-label").boundingBox();
    if (label) {
      expect(
        label.width,
        `折叠态文字宽 ${label.width}px / 高 ${label.height}px：文字仍是竖排的`,
      ).toBeGreaterThan(label.height);
    }

    await rail.click();
    await expect(page.getByTitle(/收起舟卡/).first(), "点开横条没有回到展开态").toBeVisible({
      timeout: 10_000,
    });
  });
});
