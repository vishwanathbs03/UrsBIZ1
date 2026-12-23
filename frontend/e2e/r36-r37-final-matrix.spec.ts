import fs from "node:fs";
import path from "node:path";
import { expect, test, type Page } from "@playwright/test";

/**
 * R36 & R37 Final Verification Matrix across desktop-light, desktop-dark,
 * mobile-light (390px), and mobile-dark (390px).
 *
 * Activated only when R36_ACTIVE=1 by scratch/run_r36_r37_e2e.py using a
 * disposable local PG18 cluster, isolated temp REPORTS_STORAGE_DIR, and
 * offline AI_PROVIDER=placeholder.
 */
const R36_ACTIVE = process.env.R36_ACTIVE === "1";
const R36_PHASE = process.env.R36_PHASE || "main"; // main | revoked | post-restart | flag-off
const BASE_URL = process.env.E2E_BASE_URL || "http://127.0.0.1:3009";
const OUT_DIR = path.resolve(process.cwd(), "..", "test-results", "r36-r37-screenshots");
const EVIDENCE_DIR = path.resolve(process.cwd(), "..", "test-results", "r36-r37-evidence");

function ensureDir(p: string) {
  fs.mkdirSync(p, { recursive: true });
}

async function waitSplashGone(page: Page) {
  await expect(page.locator('[aria-label="Loading UrsBiz"]')).toHaveCount(0, { timeout: 25_000 });
}

async function enforceTheme(page: Page, desired: "light" | "dark") {
  await page.evaluate((theme) => {
    window.localStorage.setItem("ursbiz.theme", theme);
    if (theme === "dark") {
      document.documentElement.classList.add("dark");
      document.documentElement.classList.remove("light");
    } else {
      document.documentElement.classList.remove("dark");
      document.documentElement.classList.add("light");
    }
  }, desired);
}

async function assertSingleMain(page: Page, label: string) {
  const count = await page.locator("main").count();
  expect(count, `Expected single <main> on ${label}, got ${count}`).toBe(1);
}

async function assertNoHorizontalOverflow(page: Page, label: string) {
  const res = await page.evaluate(() => ({
    scrollW: document.documentElement.scrollWidth,
    innerW: window.innerWidth,
  }));
  expect(
    res.scrollW <= res.innerW + 2,
    `Horizontal overflow on ${label}: scrollWidth=${res.scrollW} > innerWidth=${res.innerW}`,
  ).toBe(true);
}

async function openProfileSheet(page: Page, isMobile: boolean) {
  const desktopTrigger = page.getByRole("button", { name: /Open profile panel/i });
  if (!isMobile && (await desktopTrigger.isVisible().catch(() => false))) {
    await desktopTrigger.click();
    return;
  }
  const drawerBtn = page.locator('button[aria-controls="mobile-drawer"]').first();
  if (await drawerBtn.isVisible().catch(() => false)) {
    const mobileProfile = page.getByRole("button", { name: /Businesses & Profile/i }).first();
    if (!(await mobileProfile.isVisible().catch(() => false))) {
      await drawerBtn.click();
    }
    await expect(mobileProfile).toBeVisible({ timeout: 10_000 });
    await mobileProfile.click();
    await expect(page.getByRole("button", { name: /Add a business/i })).toBeVisible({ timeout: 10_000 });
    return;
  }
  await desktopTrigger.click();
}

async function loginUI(page: Page, email: string, password: string, theme: "light" | "dark") {
  await page.goto(`${BASE_URL}/login`, { waitUntil: "domcontentloaded" });
  await enforceTheme(page, theme);
  await waitSplashGone(page);
  await page.locator('input[type="email"]').first().fill(email);
  await page.locator("#password").fill(password);
  await page.locator('button[type="submit"]').first().click();
  await expect(page).toHaveURL(/\/dashboard/, { timeout: 25_000 });
  await enforceTheme(page, theme);
  await waitSplashGone(page);
}

async function logoutUI(page: Page, isMobile: boolean) {
  await openProfileSheet(page, isMobile);
  const signOutBtn = page.getByRole("button", { name: /Sign out|Log out/i }).first();
  await expect(signOutBtn).toBeVisible({ timeout: 10_000 });
  await Promise.all([
    page.waitForResponse((r) => r.url().includes("/api/v1/auth/logout"), { timeout: 15_000 }).catch(() => null),
    signOutBtn.click(),
  ]);
  await expect(page).toHaveURL(/\/login/, { timeout: 20_000 });
  await waitSplashGone(page);
}

async function switchBusinessViaUI(page: Page, isMobile: boolean, targetName: string) {
  await openProfileSheet(page, isMobile);
  const row = page.locator('ul[aria-label="Business list"] li', { hasText: targetName }).first();
  await expect(row).toBeVisible({ timeout: 10_000 });
  const switchBtn = row.getByRole("button", { name: /^Switch$/i });
  await expect(switchBtn).toBeVisible({ timeout: 10_000 });
  await switchBtn.click();
  await page.keyboard.press("Escape").catch(() => undefined);
}

async function assertNoButtonOverlaps(page: Page, selector: string, label: string) {
  const overlaps = await page.evaluate((sel) => {
    const els = Array.from(document.querySelectorAll(sel)).filter((el) => {
      const r = el.getBoundingClientRect();
      const s = window.getComputedStyle(el);
      return r.width > 0 && r.height > 0 && s.visibility !== "hidden" && s.display !== "none";
    });
    const hits: string[] = [];
    for (let i = 0; i < els.length; i++) {
      for (let j = i + 1; j < els.length; j++) {
        const a = els[i].getBoundingClientRect();
        const b = els[j].getBoundingClientRect();
        const ix = Math.max(0, Math.min(a.right, b.right) - Math.max(a.left, b.left));
        const iy = Math.max(0, Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top));
        if (ix > 2 && iy > 2) {
          hits.push(`${els[i].getAttribute("aria-label") || els[i].textContent?.trim()} <-> ${els[j].getAttribute("aria-label") || els[j].textContent?.trim()}`);
        }
      }
    }
    return hits;
  }, selector);
  expect(overlaps, `Overlapping controls in ${label}: ${overlaps.join("; ")}`).toEqual([]);
}

test.describe("R36/R37 final verification matrix", () => {
  test.skip(!R36_ACTIVE, "Set R36_ACTIVE=1 via disposable PG18 harness to run R36/R37 matrix.");
  test.setTimeout(180_000);

  test("R36 handover, R37 privacy, UI fixes, switch isolation, RBAC & restart", async ({ page }, testInfo) => {
    const project = testInfo.project.name; // desktop-light | desktop-dark | mobile-light | mobile-dark
    const isMobile = project.startsWith("mobile");
    const theme: "light" | "dark" = project.endsWith("dark") ? "dark" : "light";
    ensureDir(OUT_DIR);
    ensureDir(EVIDENCE_DIR);

    const stateFile = process.env.R36_SEED_JSON || "";
    if (!stateFile || !fs.existsSync(stateFile)) {
      throw new Error(`Missing R36_SEED_JSON: ${stateFile}`);
    }
    const seed = JSON.parse(fs.readFileSync(stateFile, "utf-8"));
    page.on("dialog", (d) => d.accept());

    if (R36_PHASE === "flag-off") {
      await loginUI(page, seed.owner_email, seed.owner_password, theme);
      await expect(page.getByTestId("command-center-header")).toContainText(seed.biz_a_name, { timeout: 20_000 });
      await expect(page.getByTestId("weekly-cash-review-card")).toHaveCount(0);
      await assertSingleMain(page, "dashboard-flag-off");
      await page.screenshot({ path: path.join(OUT_DIR, `flag-off-${project}.png`), fullPage: true });
      return;
    }

    if (R36_PHASE === "revoked") {
      await page.goto(`${BASE_URL}/login`, { waitUntil: "domcontentloaded" });
      await enforceTheme(page, theme);
      await waitSplashGone(page);
      await page.locator('input[type="email"]').first().fill(seed.analyst_email);
      await page.locator("#password").fill(seed.analyst_password);
      await page.locator('button[type="submit"]').first().click();
      await page.waitForTimeout(2500);
      await enforceTheme(page, theme);
      // After membership revocation, analyst must NOT see Business A confidential cash data!
      const bodyText = (await page.locator("body").textContent()) || "";
      expect(bodyText).not.toContain("48,000.00");
      expect(bodyText).not.toContain("A-101");
      await page.screenshot({ path: path.join(OUT_DIR, `revoked-member-${project}.png`), fullPage: true });
      return;
    }

    if (R36_PHASE === "post-restart") {
      await loginUI(page, seed.owner_email, seed.owner_password, theme);
      await expect(page.getByTestId("command-center-header")).toContainText(seed.biz_a_name, { timeout: 20_000 });
      await assertSingleMain(page, `dashboard-post-restart-${project}`);
      const card = page.getByTestId("weekly-cash-review-card");
      await expect(card).toContainText("48,000.00", { timeout: 15_000 });
      await expect(card).toContainText("12,000.00 on 2026-12-18");

      await page.goto(`${BASE_URL}/reports`, { waitUntil: "domcontentloaded" });
      await enforceTheme(page, theme);
      await waitSplashGone(page);
      await page.getByRole("button", { name: /Export History/i }).click();
      await expect(page.locator("body")).toContainText("Weekly Cash Handover Comparison", { timeout: 15_000 });

      await page.goto(`${BASE_URL}/privacy`, { waitUntil: "domcontentloaded" });
      await enforceTheme(page, theme);
      await waitSplashGone(page);
      await expect(page.getByTestId("privacy-request-list")).toContainText("RESOLVED_AUDIT_RETAINED", { timeout: 15_000 });
      await expect(page.getByTestId("privacy-request-list")).toContainText("Synthetic UI support check for R37");
      await page.screenshot({ path: path.join(OUT_DIR, `post-restart-privacy-${project}.png`), fullPage: true });
      return;
    }

    // ---- MAIN PHASE ----
    // 1. Dashboard: single <main>, First Gap clipping, RadarChart label bounds, 390px overflow
    await loginUI(page, seed.owner_email, seed.owner_password, theme);
    await expect(page.getByTestId("command-center-header")).toContainText(seed.biz_a_name, { timeout: 20_000 });
    await assertSingleMain(page, `dashboard-${project}`);
    const card = page.getByTestId("weekly-cash-review-card");
    await expect(card).toContainText("48,000.00", { timeout: 15_000 });
    await expect(card).toContainText("12,000.00 on 2026-12-18");

    const gapCheck = await page.getByTestId("weekly-first-gap-tile").evaluate((el) => {
      const r = el.getBoundingClientRect();
      return {
        scrollW: el.scrollWidth,
        clientW: el.clientWidth,
        right: r.right,
        innerW: window.innerWidth,
      };
    });
    expect(gapCheck.scrollW <= gapCheck.clientW + 2, `First Gap tile clipped: ${JSON.stringify(gapCheck)}`).toBe(true);
    expect(gapCheck.right <= gapCheck.innerW + 2, `First Gap overflows viewport: ${JSON.stringify(gapCheck)}`).toBe(true);

    // Check RadarChart SVG labels stay inside viewport
    const radarSvg = page.locator('svg[role="img"]').first();
    if (await radarSvg.isVisible().catch(() => false)) {
      const textBounds = await radarSvg.evaluate((svg) => {
        const vw = window.innerWidth;
        const bad: string[] = [];
        svg.querySelectorAll("text").forEach((t) => {
          const r = t.getBoundingClientRect();
          if (r.width > 0 && (r.left < -1 || r.right > vw + 1)) {
            bad.push(`${t.textContent?.trim()}: left=${Math.round(r.left)} right=${Math.round(r.right)} vw=${vw}`);
          }
        });
        return bad;
      });
      expect(textBounds, `RadarChart labels clipped: ${textBounds.join(", ")}`).toEqual([]);
    }

    await assertNoHorizontalOverflow(page, `dashboard-${project}`);
    await page.screenshot({ path: path.join(OUT_DIR, `01-dashboard-${project}.png`), fullPage: true });

    // 2. No-refresh A -> B -> A switch with delayed twin response & intermediate DOM sampling
    let delayNextTwin = true;
    await page.route("**/api/v1/business/twin**", async (route) => {
      if (delayNextTwin) {
        delayNextTwin = false;
        await new Promise((r) => setTimeout(r, 800));
      }
      await route.continue();
    });
    await page.evaluate(() => {
      (window as unknown as { __r36Samples: Array<{ h: string; c: string }> }).__r36Samples = [];
      (window as unknown as { __r36Timer: number }).__r36Timer = window.setInterval(() => {
        const h = document.querySelector('[data-testid="command-center-header"]')?.textContent || "";
        const c = document.querySelector('[data-testid="weekly-cash-review-card"]')?.textContent || "";
        (window as unknown as { __r36Samples: Array<{ h: string; c: string }> }).__r36Samples.push({ h, c });
      }, 60);
    });
    await switchBusinessViaUI(page, isMobile, seed.biz_b_name);
    await expect(page.getByTestId("command-center-header")).toContainText(seed.biz_b_name, { timeout: 25_000 });
    await expect(page.getByTestId("weekly-cash-review-card")).toContainText("Opening cash balance missing", { timeout: 20_000 });
    const samples: Array<{ h: string; c: string }> = await page.evaluate(() => {
      window.clearInterval((window as unknown as { __r36Timer: number }).__r36Timer);
      return (window as unknown as { __r36Samples: Array<{ h: string; c: string }> }).__r36Samples;
    });
    const mixed = samples.filter((s) => s.h.includes(seed.biz_b_name) && (s.h.includes(seed.biz_a_name) || s.c.includes("48,000.00")));
    expect(mixed, `Mixed business frames during switch: ${JSON.stringify(mixed.slice(0, 2))}`).toEqual([]);
    await page.unroute("**/api/v1/business/twin**");

    await switchBusinessViaUI(page, isMobile, seed.biz_a_name);
    await expect(page.getByTestId("command-center-header")).toContainText(seed.biz_a_name, { timeout: 25_000 });
    await expect(page.getByTestId("weekly-cash-review-card")).toContainText("48,000.00", { timeout: 20_000 });

    // 3. /assistant: wait past session check, verify zero overlapping controls & mobile drawer close
    await page.goto(`${BASE_URL}/assistant`, { waitUntil: "domcontentloaded" });
    await enforceTheme(page, theme);
    await waitSplashGone(page);
    await expect(page.getByText(/Checking your session/i)).toHaveCount(0, { timeout: 20_000 });
    await expect(page.getByTestId("provider-status-pill")).toBeVisible({ timeout: 20_000 });
    await assertSingleMain(page, `assistant-${project}`);
    await assertNoButtonOverlaps(page, "header button", `assistant-header-${project}`);
    await assertNoHorizontalOverflow(page, `assistant-${project}`);
    await page.screenshot({ path: path.join(OUT_DIR, `02-assistant-${project}.png`), fullPage: true });

    if (project === "mobile-light") {
      await page.getByRole("button", { name: /Toggle chat history/i }).click();
      await expect(page.getByRole("button", { name: /Close chat history/i })).toBeVisible({ timeout: 5_000 });
      await page.screenshot({ path: path.join(OUT_DIR, `02b-assistant-drawer-${project}.png`), fullPage: true });
      await page.keyboard.press("Escape");
      await expect(page.getByRole("button", { name: /Close chat history/i })).toHaveCount(0, { timeout: 5_000 });
    }

    // 4. /reports: Weekly Cash Handover preview, generate, download, verify & business switch clear
    await page.goto(`${BASE_URL}/reports`, { waitUntil: "domcontentloaded" });
    await enforceTheme(page, theme);
    await waitSplashGone(page);
    await expect(page.getByText(/Weekly Cash Handover Comparison/i)).toBeVisible({ timeout: 20_000 });
    await assertSingleMain(page, `reports-${project}`);
    await assertNoHorizontalOverflow(page, `reports-${project}`);

    if (project === "desktop-light") {
      // Open config for Weekly Cash Handover Comparison
      const handoverCard = page.locator("div.rounded-xl.border.bg-card", { hasText: "Weekly Cash Handover Comparison" }).first();
      await handoverCard.getByRole("button", { name: /^Export$/i }).click();
      const cfgDialog = page.getByRole("dialog", { name: /Report Configuration/i });
      await expect(cfgDialog).toBeVisible({ timeout: 10_000 });
      const dateInputs = cfgDialog.locator('input[type="date"]');
      await dateInputs.nth(0).fill("2026-12-14");
      await dateInputs.nth(1).fill("2026-12-20");
      await cfgDialog.getByRole("button", { name: /Preview Evidence/i }).click();

      const previewDialog = page.getByRole("dialog", { name: /Report Preview/i });
      await expect(previewDialog).toBeVisible({ timeout: 15_000 });
      await expect(previewDialog).toContainText("24,000.00");
      await expect(previewDialog).toContainText("14,000.00");
      await expect(previewDialog).toContainText("22,000.00");
      await expect(previewDialog).toContainText("12,000.00");
      await expect(previewDialog).toContainText("ಸಾಪ್ತಾಹಿಕ");
      await expect(previewDialog).toContainText(seed.biz_a_name);
      await expect(previewDialog).toContainText("UTIL-02");
      await expect(previewDialog).toContainText("B-102");
      await expect(previewDialog).toContainText("C-103");
      await page.screenshot({ path: path.join(OUT_DIR, `03-handover-preview-${project}.png`), fullPage: false });

      // Generate & download PDF directly from preview
      const [pdfDl] = await Promise.all([
        page.waitForEvent("download", { timeout: 25_000 }),
        previewDialog.getByRole("button", { name: /Generate & Download PDF/i }).click(),
      ]);
      const pdfDest = path.join(EVIDENCE_DIR, "sample_weekly_cash_handover.pdf");
      await pdfDl.saveAs(pdfDest);
      const pdfHeader = fs.readFileSync(pdfDest).subarray(0, 4).toString("ascii");
      expect(pdfHeader).toBe("%PDF");

      // Also generate CSV directly to save a readable comparison artifact and test exact report_id archive
      await handoverCard.getByRole("button", { name: /^Export$/i }).click();
      await expect(cfgDialog).toBeVisible({ timeout: 10_000 });
      await cfgDialog.locator('input[type="date"]').nth(0).fill("2026-12-14");
      await cfgDialog.locator('input[type="date"]').nth(1).fill("2026-12-20");
      await cfgDialog.getByRole("button", { name: /CSV Raw Table/i }).click();
      const [csvDl] = await Promise.all([
        page.waitForEvent("download", { timeout: 25_000 }),
        cfgDialog.getByRole("button", { name: /Generate & Download CSV/i }).click(),
      ]);
      const csvDest = path.join(EVIDENCE_DIR, "sample_weekly_cash_handover.csv");
      await csvDl.saveAs(csvDest);
      const csvText = fs.readFileSync(csvDest, "utf-8");
      expect(csvText).toContain("24,000.00");
      expect(csvText).toContain("14,000.00");
      expect(csvText).toContain("22,000.00");
      expect(csvText).toContain("12,000.00");
      expect(csvText).toContain("ಸಾಪ್ತಾಹಿಕ ನಗದು ಹಸ್ತಾಂತರ ವರದಿ");

      // Switch to Export History tab and test exact report_id archive (generate one extra CSV to archive safely)
      await handoverCard.getByRole("button", { name: /^Export$/i }).click();
      await expect(cfgDialog).toBeVisible({ timeout: 10_000 });
      await cfgDialog.getByRole("button", { name: /CSV Raw Table/i }).click();
      const [extraDl] = await Promise.all([
        page.waitForEvent("download", { timeout: 25_000 }),
        cfgDialog.getByRole("button", { name: /Generate & Download CSV/i }).click(),
      ]);
      await extraDl.path();

      await page.getByRole("button", { name: /Export History/i }).click();
      const rowsBefore = await page.locator('tbody tr[data-testid^="report-row-"]').count();
      expect(rowsBefore).toBeGreaterThanOrEqual(3);
      await page.screenshot({ path: path.join(OUT_DIR, `03-reports-history-${project}.png`), fullPage: true });
      const firstRowTestId = await page.locator('tbody tr[data-testid^="report-row-"]').first().getAttribute("data-testid");
      await page.locator('tbody tr[data-testid^="report-row-"]').first().getByRole("button", { name: /Archive/i }).click();
      await expect(page.locator(`tr[data-testid="${firstRowTestId}"]`)).toHaveCount(0, { timeout: 15_000 });
      const rowsAfter = await page.locator('tbody tr[data-testid^="report-row-"]').count();
      expect(rowsAfter).toBe(rowsBefore - 1);

      // Verify Escape closes config modal
      await page.getByRole("button", { name: /Report Catalogue/i }).click();
      await handoverCard.getByRole("button", { name: /^Export$/i }).click();
      await expect(cfgDialog).toBeVisible();
      await page.keyboard.press("Escape");
      await expect(cfgDialog).toHaveCount(0);
    } else {
      await page.screenshot({ path: path.join(OUT_DIR, `03-reports-${project}.png`), fullPage: true });
    }

    // 5. /privacy: notice, retention table, export JSON, submit + resolve (desktop-light)
    await page.goto(`${BASE_URL}/privacy`, { waitUntil: "domcontentloaded" });
    await enforceTheme(page, theme);
    await waitSplashGone(page);
    await assertSingleMain(page, `privacy-${project}`);
    await expect(page.locator("body")).toContainText("Legal Review Pending");
    await expect(page.locator("body")).toContainText("Pending counsel designation");
    await assertNoHorizontalOverflow(page, `privacy-${project}`);

    if (project === "desktop-light") {
      // Export active business JSON and inspect
      const [expDl] = await Promise.all([
        page.waitForEvent("download", { timeout: 20_000 }),
        page.getByRole("button", { name: /Export Active Business Data/i }).click(),
      ]);
      const expDest = path.join(EVIDENCE_DIR, "sample_privacy_export_biz_a.json");
      await expDl.saveAs(expDest);
      const expJson = JSON.parse(fs.readFileSync(expDest, "utf-8"));
      expect(expJson.business.id).toBe(seed.biz_a_id);
      expect(JSON.stringify(expJson)).not.toContain(seed.biz_b_name);
      expect(JSON.stringify(expJson)).not.toContain("password_hash");

      // Submit fictional support request & resolve keeping original reason
      const ctrl = page.getByTestId("privacy-data-controls");
      await ctrl.locator("select").selectOption("support");
      await ctrl.locator('input[type="text"]').first().fill("Synthetic UI support check for R37");
      await ctrl.getByRole("button", { name: /Submit Privacy Request/i }).click();
      await expect(ctrl.getByTestId("privacy-request-list")).toContainText("LOGGED_PENDING_MANUAL_REVIEW", { timeout: 15_000 });
      await expect(ctrl.getByTestId("privacy-request-list")).toContainText("Synthetic UI support check for R37");
      const actionSelect = ctrl.getByLabel(/Action taken for request/i).first();
      await actionSelect.selectOption("support_answered");
      const outcomeSelect = ctrl.getByLabel(/Outcome for request/i).first();
      await outcomeSelect.selectOption("completed_manually");
      const resolveInput = ctrl.getByPlaceholder(/Resolution note/i).first();
      await resolveInput.fill("Resolved manually in pilot check; audit retained.");
      await ctrl.getByRole("button", { name: /Resolve \(Keep Audit\)/i }).first().click();
      await expect(ctrl.getByTestId("privacy-request-list")).toContainText("RESOLVED_AUDIT_RETAINED", { timeout: 15_000 });
      await expect(ctrl.getByTestId("privacy-request-list")).toContainText("support_answered", { timeout: 10_000 });
      await expect(ctrl.getByTestId("privacy-request-list")).toContainText("completed_manually", { timeout: 10_000 });
      await expect(ctrl.getByTestId("privacy-request-list")).toContainText("Synthetic UI support check for R37");
    }
    await page.screenshot({ path: path.join(OUT_DIR, `04-privacy-${project}.png`), fullPage: true });

    // 6. Analyst RBAC check (once in desktop-light): can download/generate, CANNOT resolve privacy or delete report!
    if (project === "desktop-light") {
      await page.goto(`${BASE_URL}/dashboard`, { waitUntil: "domcontentloaded" });
      await waitSplashGone(page);
      await logoutUI(page, isMobile);

      await loginUI(page, seed.analyst_email, seed.analyst_password, theme);
      await page.goto(`${BASE_URL}/privacy`, { waitUntil: "domcontentloaded" });
      await waitSplashGone(page);
      await expect(page.getByTestId("privacy-data-controls")).toContainText("Active role: Analyst", { timeout: 15_000 });
      await expect(page.getByRole("button", { name: /Resolve \(Keep Audit\)/i })).toHaveCount(0);

      await page.goto(`${BASE_URL}/reports`, { waitUntil: "domcontentloaded" });
      await waitSplashGone(page);
      await page.getByRole("button", { name: /Export History/i }).click();
      await page.locator('tbody tr[data-testid^="report-row-"]').first().getByRole("button", { name: /Archive/i }).click();
      await expect(page.locator("body")).toContainText(/403|denied|permission|failed/i, { timeout: 10_000 });
      await page.screenshot({ path: path.join(OUT_DIR, `05-analyst-report-denied-${project}.png`), fullPage: true });
    }
  });
});
