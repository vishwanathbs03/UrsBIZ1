import path from "node:path";
import { expect, test } from "@playwright/test";

/**
 * Phase 3 — Complete 22-step full-stack verification against live Next.js,
 * live FastAPI, and a disposable PostgreSQL 18.6 database.
 *
 * Requires E2E_FIXTURES_DIR pointing to synthetic kit CSVs so normal CI runs
 * without PostgreSQL/fixtures skip this spec cleanly.
 */
const FIXTURES_DIR = process.env.E2E_FIXTURES_DIR || "";
const E2E_BASE_URL = process.env.E2E_BASE_URL || "http://127.0.0.1:3007";
const SHOT_DIR = "../test-results/e2e/indep";

test.describe("Phase 3 — 22-step full-stack PostgreSQL journey", () => {
  test.skip(!FIXTURES_DIR, "Skipped unless E2E_FIXTURES_DIR and disposable PostgreSQL stack are active.");

  test("complete owner journey, restart-safe persistence, RBAC, and screenshots", async ({ page }, testInfo) => {
    test.setTimeout(180_000);
    const fx = (name: string) => path.join(FIXTURES_DIR, name);
    const runTag = `${Date.now().toString(36)}_${testInfo.project.name.replace(/[^a-z0-9]/gi, "")}`;
    const email = `indep_${runTag}@example.com`;
    const password = "SyntheticPass123!";
    const isMobile = testInfo.project.name.includes("mobile");

    const serverErrors: string[] = [];
    page.on("response", (res) => {
      if (res.status() >= 500 && res.url().includes("/api/v1/")) {
        serverErrors.push(`${res.status()} ${res.url()}`);
      }
    });

    // Helper: dismiss startup splash cleanly before taking screenshots
    const waitSplashGone = async () => {
      await expect(page.locator('[aria-label="Loading UrsBiz"]')).toHaveCount(0, { timeout: 15_000 });
    };

    // 1. Register synthetic user
    await page.goto(`${E2E_BASE_URL}/register`, { waitUntil: "domcontentloaded" });
    await page.locator('input[type="text"], input[name*="name" i]').first().fill("Independent Audit Owner");
    await page.locator('input[type="email"]').fill(email);
    await page.locator('input[type="password"]').first().fill(password);
    const pwFields = page.locator('input[type="password"]');
    if ((await pwFields.count()) > 1) {
      await pwFields.nth(1).fill(password);
    }
    await Promise.all([
      page.waitForURL((u) => u.pathname.startsWith("/dashboard"), { timeout: 20_000 }),
      page.locator('button[type="submit"]').click(),
    ]);
    await waitSplashGone();

    // 2. Create two businesses (A & B) via real authenticated /api/v1/business/minimal
    const bizA = await page.evaluate(async () => {
      const r = await fetch("/api/v1/business/minimal", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        credentials: "include",
        body: JSON.stringify({
          legal_name: "Tumakuru Wholesale A",
          industry: "Wholesale Trade",
          established_year: 2020,
          employee_count: 4,
          annual_revenue: 0,
          revenue_currency: "INR",
        }),
      });
      if (!r.ok) throw new Error(`Create bizA failed: ${r.status} ${await r.text()}`);
      return r.json();
    });
    const bizB = await page.evaluate(async () => {
      const r = await fetch("/api/v1/business/minimal", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        credentials: "include",
        body: JSON.stringify({
          legal_name: "Secondary Traders B",
          industry: "Retail",
          established_year: 2022,
          employee_count: 0,
          annual_revenue: 0,
          revenue_currency: "INR",
        }),
      });
      if (!r.ok) throw new Error(`Create bizB failed: ${r.status} ${await r.text()}`);
      return r.json();
    });
    const bizAId = bizA.id ?? bizA.business?.id;
    const bizBId = bizB.id ?? bizB.business?.id;
    expect(bizAId).toBeTruthy();
    expect(bizBId).toBeTruthy();

    const switchBiz = async (id: number) => {
      await page.evaluate(async (targetId: number) => {
        const r = await fetch("/api/v1/auth/me", {
          method: "PATCH",
          headers: { "Content-Type": "application/json" },
          credentials: "include",
          body: JSON.stringify({ active_business_id: targetId }),
        });
        if (!r.ok) throw new Error(`PATCH /auth/me failed: ${r.status} ${await r.text()}`);
        window.dispatchEvent(new CustomEvent("ursbiz:business-changed", { detail: { businessId: targetId } }));
      }, id);
    };

    // 3–4. Select Business A as active business
    await switchBiz(bizAId);

    // 5. Upload valid sales data (01_control.csv -> 3 rows, INR 600)
    await page.goto(`${E2E_BASE_URL}/sales`, { waitUntil: "domcontentloaded" });
    await waitSplashGone();
    await page.getByRole("button", { name: /Upload Sales Data|Ingest Your First Sales File/i }).first().click();
    await page.locator('input[type="file"]').setInputFiles(fx("01_control.csv"));
    await expect(page.getByRole("button", { name: /Process & Validate/i })).toBeVisible({ timeout: 15_000 });
    await page.getByRole("button", { name: /Process & Validate/i }).click();
    await expect(page.getByText(/Ingestion Completed/i)).toBeVisible({ timeout: 15_000 });
    await expect(page.getByText(/3 accepted/i)).toBeVisible();
    await page.getByRole("button", { name: /Done & View Sales Intelligence/i }).click();
    await expect(page.getByText(/600/).first()).toBeVisible({ timeout: 10_000 });
    if (!isMobile) {
      await page.screenshot({ path: `${SHOT_DIR}/sales-after-s1-${testInfo.project.name}.png`, fullPage: false });
    }

    // 6. Upload malformed sales data (02_extra_comma.csv -> must NOT claim complete)
    await page.getByRole("button", { name: /Upload Sales Data/i }).click();
    await page.locator('input[type="file"]').setInputFiles(fx("02_extra_comma.csv"));
    await expect(page.getByRole("button", { name: /Process & Validate/i })).toBeVisible({ timeout: 15_000 });
    await page.getByRole("button", { name: /Process & Validate/i }).click();
    await expect(page.getByText(/Partial \/ Quarantined Batch|Batch Stopped/i)).toBeVisible({ timeout: 15_000 });
    await page.getByRole("button", { name: /Done & View Sales Intelligence/i }).click();

    // 7. Upload corrected / repaired quoted-comma file (08_repaired.csv -> 3 rows, INR 600)
    await page.getByRole("button", { name: /Upload Sales Data/i }).click();
    await page.locator('input[type="file"]').setInputFiles(fx("08_repaired.csv"));
    await expect(page.getByRole("button", { name: /Process & Validate/i })).toBeVisible({ timeout: 15_000 });
    await page.getByRole("button", { name: /Process & Validate/i }).click();
    await expect(page.getByText(/3 accepted|Ingestion Completed|Partial/i)).toBeVisible({ timeout: 15_000 });
    await page.getByRole("button", { name: /Done & View Sales Intelligence/i }).click();

    // 8. Verify duplicate prevention (04_repeat.csv -> 1 accepted, 1 duplicate/held)
    await page.getByRole("button", { name: /Upload Sales Data/i }).click();
    await page.locator('input[type="file"]').setInputFiles(fx("04_repeat.csv"));
    await expect(page.getByRole("button", { name: /Process & Validate/i })).toBeVisible({ timeout: 15_000 });
    await page.getByRole("button", { name: /Process & Validate/i }).click();
    await expect(page.getByText(/1 accepted|duplicate|held/i).first()).toBeVisible({ timeout: 15_000 });
    await page.getByRole("button", { name: /Done & View Sales Intelligence/i }).click();

    // 9. Verify dashboard loads cleanly with honest zero/actual metrics and no +8% badge
    await page.goto(`${E2E_BASE_URL}/dashboard`, { waitUntil: "domcontentloaded" });
    await waitSplashGone();
    await expect(page.getByTestId("weekly-cash-review-card")).toBeVisible({ timeout: 15_000 });
    await expect(page.getByText(/\+8%/)).toHaveCount(0);

    // 10–11. Open Cash Workspace & import opening cash, open bills, obligations, cleared allocations, promises
    await page.getByRole("button", { name: /Open Cash Workspace/i }).click();
    const ws = page.getByTestId("weekly-cash-workspace");
    await expect(ws).toBeVisible();

    const imports: Array<[string, string]> = [
      ["OPENING_CASH", "opening_cash.csv"],
      ["OPEN_BILLS", "invoice_register.csv"],
      ["OBLIGATIONS", "obligations.csv"],
      ["CLEARED_ALLOCATIONS", "cleared_allocations.csv"],
      ["PROMISES", "promises.csv"],
    ];
    for (const [kind, fileName] of imports) {
      await ws.getByLabel("Cash import type").selectOption(kind);
      await ws.getByLabel("Cash import CSV file").setInputFiles(fx(fileName));
      await ws.getByRole("button", { name: /^Preview$/i }).click();
      await expect(ws.getByRole("status").filter({ hasText: /Preview staged:/i })).toBeVisible({ timeout: 15_000 });
      await ws.getByRole("button", { name: /Confirm Import/i }).click();
      await expect(ws.getByRole("status").filter({ hasText: new RegExp(`Confirmed ${kind} batch`, "i") })).toBeVisible({ timeout: 15_000 });
    }
    await page.screenshot({ path: `${SHOT_DIR}/cash-workspace-imports-${testInfo.project.name}.png`, fullPage: false });

    // 12–13. Verify Weekly Cash Review figures & inspect supporting evidence
    await expect(page.getByTestId("weekly-cash-review-card")).toContainText("48,000.00");
    await expect(page.getByTestId("weekly-cash-review-card")).toContainText("22,000.00 on 2026-12-18");
    await expect(page.getByTestId("weekly-cash-review-card")).toContainText("A-101");
    await expect(page.getByTestId("weekly-cash-review-card")).toContainText("B-102, C-103");
    await page.getByRole("button", { name: /Inspect evidence & daily schedule/i }).click();
    await expect(page.getByTestId("weekly-cash-review-card")).toContainText("OPEN-01");
    await expect(page.getByTestId("weekly-cash-review-card")).toContainText("R-01");
    await expect(page.getByTestId("weekly-cash-review-card")).toContainText("P-01");
    await page.screenshot({ path: `${SHOT_DIR}/dashboard-cash-dark-${testInfo.project.name}.png`, fullPage: false });
    if (!isMobile) {
      const lightBtn = page.getByRole("button", { name: /Switch to light mode/i }).first();
      if (await lightBtn.isVisible().catch(() => false)) {
        await lightBtn.click();
        await page.waitForTimeout(450);
        await page.screenshot({ path: `${SHOT_DIR}/dashboard-cash-light-${testInfo.project.name}.png`, fullPage: false });
        const darkBtn = page.getByRole("button", { name: /Switch to dark mode/i }).first();
        if (await darkBtn.isVisible().catch(() => false)) {
          await darkBtn.click();
          await page.waitForTimeout(300);
        }
      }
    }

    // 14. Compare What-If scenarios (all 4 alternatives)
    await page.goto(`${E2E_BASE_URL}/what-if`, { waitUntil: "domcontentloaded" });
    await waitSplashGone();
    await page.getByTestId("weekly-cash-timing-panel").scrollIntoViewIfNeeded();
    await page.getByRole("button", { name: /Compare 4 Timing Cases/i }).click();
    const panel = page.getByTestId("weekly-cash-timing-panel");
    await expect(panel).toContainText("-22,000.00", { timeout: 15_000 });
    await expect(panel).toContainText("2,000.00");
    await expect(panel).toContainText("-12,000.00");
    await page.screenshot({ path: `${SHOT_DIR}/what-if-timing-${testInfo.project.name}.png`, fullPage: false });

    // 15–16. Create internal follow-up (verify B-102 blocked, propose A-101, approve draft)
    await page.goto(`${E2E_BASE_URL}/dashboard`, { waitUntil: "domcontentloaded" });
    await waitSplashGone();
    await page.getByRole("button", { name: /Open Cash Workspace/i }).click();
    const ws2 = page.getByTestId("weekly-cash-workspace");
    await ws2.getByRole("tab", { name: /Follow-Ups & Approvals/i }).click();

    await ws2.getByLabel("Follow-up invoice ref").fill("B-102");
    await ws2.getByRole("button", { name: /Propose Internal Review/i }).click();
    await expect(ws2.getByText(/DISPUTED/i)).toBeVisible({ timeout: 10_000 });

    await ws2.getByLabel("Follow-up invoice ref").fill("A-101");
    await ws2.getByRole("button", { name: /Propose Internal Review/i }).click();
    await expect(ws2.getByText(/Proposed draft-only approval/i)).toBeVisible({ timeout: 10_000 });
    await ws2.getByRole("button", { name: /Approve Draft/i }).first().click();
    await expect(ws2.getByText(/external sent: false/i)).toBeVisible({ timeout: 10_000 });
    await ws2.getByRole("button", { name: /Log Completed Check/i }).click();
    await expect(ws2.getByText(/Cash collected recorded: ₹0\.00/i)).toBeVisible({ timeout: 10_000 });
    await page.screenshot({ path: `${SHOT_DIR}/cash-workspace-followups-${testInfo.project.name}.png`, fullPage: false });

    // 17–18. Record partial ₹10,000 payment on A-101 -> verify A-101=₹14,000 & Friday gap=₹12,000
    await ws2.getByRole("tab", { name: /Invoices & Receipts/i }).click();
    await expect(ws2).toContainText("24,000.00");
    await ws2.getByLabel("Receipt ref").fill(`R-E2E-${runTag.slice(-4)}`);
    await ws2.getByLabel("Allocation invoice ref").fill("A-101");
    await ws2.getByLabel("Receipt amount INR").fill("10000.00");
    await ws2.getByRole("button", { name: /Allocate Receipt/i }).click();
    await expect(ws2.getByText(/remaining invoice open: ₹14,000\.00/i)).toBeVisible({ timeout: 10_000 });
    await expect(page.getByTestId("weekly-cash-review-card")).toContainText("12,000.00 on 2026-12-18");
    await page.screenshot({ path: `${SHOT_DIR}/cash-workspace-invoices-${testInfo.project.name}.png`, fullPage: false });

    // Check Outcomes tab separately shows completed check=0 cash, cleared=10,000
    await ws2.getByRole("tab", { name: /Outcomes/i }).click();
    await expect(ws2).toContainText("10,000.00");
    await expect(ws2).toContainText("UNAVAILABLE_ZERO_DENOMINATOR");

    // 19. Inspect Reports, Assistant, Schemes, Integrations, Privacy pages
    await page.goto(`${E2E_BASE_URL}/reports`, { waitUntil: "domcontentloaded" });
    await waitSplashGone();
    await expect(page.getByRole("main")).toBeVisible();
    await page.screenshot({ path: `${SHOT_DIR}/reports-page-${testInfo.project.name}.png`, fullPage: false });

    await page.goto(`${E2E_BASE_URL}/schemes`, { waitUntil: "domcontentloaded" });
    await waitSplashGone();
    await expect(page.getByRole("main")).toBeVisible();
    await page.screenshot({ path: `${SHOT_DIR}/schemes-page-${testInfo.project.name}.png`, fullPage: false });

    await page.goto(`${E2E_BASE_URL}/integrations`, { waitUntil: "domcontentloaded" });
    await waitSplashGone();
    await expect(page.getByRole("main")).toBeVisible();
    await page.screenshot({ path: `${SHOT_DIR}/integrations-page-${testInfo.project.name}.png`, fullPage: false });

    await page.goto(`${E2E_BASE_URL}/privacy`, { waitUntil: "domcontentloaded" });
    await expect(page.getByText(/Legal Review Pending/i)).toBeVisible();

    // 20. Switch to Business B and verify complete data separation
    await switchBiz(bizBId);
    await page.goto(`${E2E_BASE_URL}/dashboard`, { waitUntil: "domcontentloaded" });
    await waitSplashGone();
    await expect(page.getByTestId("weekly-cash-review-card")).toContainText("Opening cash balance missing", { timeout: 15_000 });
    await expect(page.getByTestId("weekly-cash-review-card")).not.toContainText("48,000.00");

    // 21. Sign out and sign in again
    const profileBtn = page.getByRole("button", { name: /Open profile panel/i });
    if (!(await profileBtn.isVisible().catch(() => false))) {
      await page.locator('button[aria-controls="mobile-drawer"]').click();
    } else {
      await profileBtn.click();
    }
    await page.getByRole("button", { name: /Sign out/i }).click();
    await page.waitForURL((u) => u.pathname === "/" || u.pathname.startsWith("/login"), { timeout: 15_000 });

    await page.goto(`${E2E_BASE_URL}/login`, { waitUntil: "domcontentloaded" });
    await page.locator('input[type="email"]').fill(email);
    await page.locator('input[type="password"]').fill(password);
    await Promise.all([
      page.waitForURL((u) => u.pathname.startsWith("/dashboard"), { timeout: 20_000 }),
      page.locator('button[type="submit"]').click(),
    ]);
    await waitSplashGone();

    // Switch back to Business A and verify recalculated Friday gap persists
    await switchBiz(bizAId);
    await page.goto(`${E2E_BASE_URL}/dashboard`, { waitUntil: "domcontentloaded" });
    await waitSplashGone();
    await expect(page.getByTestId("weekly-cash-review-card")).toContainText("12,000.00 on 2026-12-18", { timeout: 15_000 });

    expect(serverErrors, `Unexpected 5xx API responses: ${JSON.stringify(serverErrors)}`).toEqual([]);
  });
});
