import fs from "node:fs";
import path from "node:path";
import { expect, test, type Page } from "@playwright/test";

/**
 * Block 1 — Active Business Consistency, Non-Owner ANALYST UX, S8 Clarity,
 * Cash Allocation Immediate Refresh, and Theme/Mobile Proof.
 *
 * Runs only when B1_ACTIVE=1 against disposable local PG18 + FastAPI + Next.js.
 */
const B1_ACTIVE = process.env.B1_ACTIVE === "1";
const B1_PHASE = process.env.B1_PHASE || "main"; // "main" | "post-restart" | "flag-off"
const BASE_URL = process.env.E2E_BASE_URL || "http://127.0.0.1:3009";
const API_URL = process.env.B1_API_URL || "http://127.0.0.1:8009";
const OUT_DIR = path.resolve(process.cwd(), "..", "test-results", "block1-screenshots");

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
  await page.locator('#password').fill(password);
  await page.locator('button[type="submit"]').first().click();
  await expect(page).toHaveURL(/\/dashboard/, { timeout: 25_000 });
  await enforceTheme(page, theme);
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

test.describe("Block 1 verification suite", () => {
  test.skip(!B1_ACTIVE, "Set B1_ACTIVE=1 via disposable PG18 harness to run Block 1 browser suite.");
  test.setTimeout(150_000);

  test("active business switch, intermediate DOM isolation, S8, cash, and ANALYST denial", async ({ page }, testInfo) => {
    const project = testInfo.project.name; // desktop-light | desktop-dark | mobile-light | mobile-dark
    const isMobile = project.startsWith("mobile");
    const theme: "light" | "dark" = project.endsWith("dark") ? "dark" : "light";
    ensureDir(OUT_DIR);

    const stateFile = process.env.B1_SEED_JSON || "";
    if (!stateFile || !fs.existsSync(stateFile)) {
      throw new Error(`Missing B1_SEED_JSON fixture file: ${stateFile}`);
    }
    const seed = JSON.parse(fs.readFileSync(stateFile, "utf-8"));

    if (B1_PHASE === "flag-off") {
      await loginUI(page, seed.owner_email, seed.owner_password, theme);
      await expect(page.getByTestId("command-center-header")).toContainText(seed.biz_a_name, { timeout: 20_000 });
      await expect(page.getByTestId("weekly-cash-review-card")).toHaveCount(0);
      await page.screenshot({ path: path.join(OUT_DIR, `flag-off-${project}.png`), fullPage: true });
      return;
    }

    if (B1_PHASE === "revoked") {
      await page.goto(`${BASE_URL}/login`, { waitUntil: "domcontentloaded" });
      await enforceTheme(page, theme);
      await waitSplashGone(page);
      await page.locator('input[type="email"]').first().fill(seed.analyst_email);
      await page.locator("#password").fill(seed.analyst_password);
      await page.locator('button[type="submit"]').first().click();
      await page.waitForTimeout(2500);
      await enforceTheme(page, theme);
      const bodyText = (await page.locator("body").textContent()) || "";
      expect(bodyText).not.toContain("48,000.00");
      expect(bodyText).not.toContain("A-101");
      await page.screenshot({ path: path.join(OUT_DIR, `revoked-analyst-${project}.png`), fullPage: true });
      return;
    }

    if (B1_PHASE === "post-restart") {
      await loginUI(page, seed.owner_email, seed.owner_password, theme);
      await expect(page.getByTestId("command-center-header")).toContainText(seed.biz_a_name, { timeout: 20_000 });
      const card = page.getByTestId("weekly-cash-review-card");
      await expect(card).toContainText("48,000.00", { timeout: 15_000 });
      await expect(card).toContainText("12,000.00 on 2026-12-18");
      await page.screenshot({ path: path.join(OUT_DIR, `post-restart-${project}.png`), fullPage: true });
      return;
    }

    // ---- MAIN PHASE ----
    // Step 1: Login as Owner & verify populated Business A dashboard
    await loginUI(page, seed.owner_email, seed.owner_password, theme);
    await expect(page.getByTestId("command-center-header")).toContainText(seed.biz_a_name, { timeout: 20_000 });
    const card = page.getByTestId("weekly-cash-review-card");
    await expect(card).toContainText("48,000.00", { timeout: 15_000 });
    await expect(card).toContainText(
      project === "desktop-light" ? "22,000.00 on 2026-12-18" : "12,000.00 on 2026-12-18",
    );
    await card.getByRole("button", { name: /Inspect evidence & daily schedule/i }).click();
    await expect(card).toContainText("R-01");
    await expect(card).toContainText("Already in Opening Cash");
    await page.screenshot({ path: path.join(OUT_DIR, `01-biz-a-before-alloc-${project}.png`), fullPage: true });
    await card.getByRole("button", { name: /Hide evidence & daily schedule/i }).click();

    // No horizontal overflow check on 390px mobile
    if (isMobile) {
      const overflow = await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth + 2);
      expect(overflow).toBe(false);
    }

    // Only run mutating UI steps once in desktop-light; all 4 projects prove switching + visual + overflow!
    if (project === "desktop-light") {
      // Step 2: Record new ₹10,000 receipt R-02 via UI & verify immediate row visibility WITHOUT reload
      await card.getByRole("button", { name: /Open Cash Workspace/i }).click();
      const ws = page.getByTestId("weekly-cash-workspace");
      await expect(ws).toBeVisible();
      await ws.getByRole("tab", { name: /Invoices & Receipts/i }).click();
      await expect(ws).toContainText("A-101");
      await ws.getByLabel("Receipt ref").fill("R-02-UI");
      await ws.getByLabel("Allocation invoice ref").fill("A-101");
      await ws.getByLabel("Receipt date").fill("2026-12-17");
      await ws.getByLabel("Receipt amount INR").fill("10000.00");
      await ws.getByRole("button", { name: /Allocate Receipt/i }).click();
      await expect(ws.getByTestId("weekly-cash-feedback")).toContainText("14,000.00", { timeout: 15_000 });
      await expect(ws).toContainText("R-02-UI", { timeout: 10_000 }); // Immediate without manual refresh!
      await expect(card).toContainText("12,000.00 on 2026-12-18", { timeout: 15_000 });
      await page.screenshot({ path: path.join(OUT_DIR, `02-biz-a-alloc-immediate-${project}.png`), fullPage: true });

      // Close workspace for clean switch screenshots
      await card.getByRole("button", { name: /Hide Cash Workspace/i }).click();
    }

    // Step 3: Prove A -> B -> A through visible switcher WITHOUT reload + delayed response intermediate DOM capture!
    let delayNextTwin = false;
    let delayHits = 0;
    await page.route("**/api/v1/business/twin**", async (route) => {
      if (delayNextTwin) {
        delayNextTwin = false;
        delayHits += 1;
        await new Promise((r) => setTimeout(r, 900));
      }
      await route.continue();
    });

    // Install intermediate DOM sampler inside page
    await page.evaluate(() => {
      (window as unknown as { __b1Samples: Array<{ t: number; header: string; cash: string }> }).__b1Samples = [];
      const timer = window.setInterval(() => {
        const hdr = document.querySelector('[data-testid="command-center-header"]')?.textContent || "";
        const cash = document.querySelector('[data-testid="weekly-cash-review-card"]')?.textContent || "";
        (window as unknown as { __b1Samples: Array<{ t: number; header: string; cash: string }> }).__b1Samples.push({
          t: Date.now(),
          header: hdr,
          cash,
        });
      }, 60);
      (window as unknown as { __b1Timer: number }).__b1Timer = timer;
    });

    delayNextTwin = true;
    await switchBusinessViaUI(page, isMobile, seed.biz_b_name);
    await expect(page.getByTestId("command-center-header")).toContainText(seed.biz_b_name, { timeout: 25_000 });
    await expect(page.getByTestId("weekly-cash-review-card")).toContainText("Opening cash balance missing", { timeout: 20_000 });
    await expect(page.getByTestId("weekly-cash-review-card")).not.toContainText("48,000.00");
    await expect(page.getByTestId("weekly-cash-review-card")).not.toContainText("A-101");
    await page.screenshot({ path: path.join(OUT_DIR, `03-biz-b-switched-${project}.png`), fullPage: true });

    // Check intermediate samples: NEVER combine Biz B name with Biz A revenue/cash marker
    const samples: Array<{ t: number; header: string; cash: string }> = await page.evaluate(() => {
      window.clearInterval((window as unknown as { __b1Timer: number }).__b1Timer);
      return (window as unknown as { __b1Samples: Array<{ t: number; header: string; cash: string }> }).__b1Samples;
    });
    const mixedFrames = samples.filter(
      (s) =>
        (s.header.includes(seed.biz_b_name) && (s.header.includes(seed.biz_a_name) || s.cash.includes("48,000.00"))) ||
        (s.header.includes(seed.biz_a_name) && s.header.includes(seed.biz_b_name)),
    );
    expect(delayHits).toBeGreaterThanOrEqual(1);
    expect(mixedFrames).toEqual([]);

    // Switch back B -> A without reload
    await switchBusinessViaUI(page, isMobile, seed.biz_a_name);
    await expect(page.getByTestId("command-center-header")).toContainText(seed.biz_a_name, { timeout: 25_000 });
    await expect(page.getByTestId("weekly-cash-review-card")).toContainText("12,000.00 on 2026-12-18", { timeout: 20_000 });
    await page.screenshot({ path: path.join(OUT_DIR, `04-biz-a-switched-back-${project}.png`), fullPage: true });

    // Save intermediate check screenshot after reload
    await page.reload({ waitUntil: "domcontentloaded" });
    await enforceTheme(page, theme);
    await waitSplashGone(page);
    await expect(page.getByTestId("command-center-header")).toContainText(seed.biz_a_name, { timeout: 20_000 });
    await expect(page.getByTestId("weekly-cash-review-card")).toContainText("12,000.00 on 2026-12-18", { timeout: 15_000 });

    if (project === "desktop-light") {
      // Step 4: Quick repeated switches A -> B -> A -> B
      await switchBusinessViaUI(page, isMobile, seed.biz_b_name);
      await switchBusinessViaUI(page, isMobile, seed.biz_a_name);
      await switchBusinessViaUI(page, isMobile, seed.biz_b_name);
      await expect(page.getByTestId("command-center-header")).toContainText(seed.biz_b_name, { timeout: 25_000 });
      await expect(page.getByTestId("weekly-cash-review-card")).toContainText("Opening cash balance missing", { timeout: 20_000 });

      // Step 5: Failed load test — 500 /api/v1/business/twin and switch to A -> must show ErrorState, never stale B!
      let failHits = 0;
      const failTwinHandler = (route: import("@playwright/test").Route) => {
        failHits += 1;
        void route.fulfill({ status: 500, json: { detail: "Synthetic failure" } });
      };
      await page.route("**/api/v1/business/twin**", failTwinHandler);
      await switchBusinessViaUI(page, isMobile, seed.biz_a_name);
      await expect(page.getByText(/Could not load the executive command center/i)).toBeVisible({ timeout: 20_000 });
      expect(failHits).toBeGreaterThanOrEqual(1);
      await expect(page.getByTestId("command-center-header")).toHaveCount(0);
      await page.unroute("**/api/v1/business/twin**", failTwinHandler);
      await page.getByRole("button", { name: /Try again/i }).click();
      await expect(page.getByTestId("command-center-header")).toContainText(seed.biz_a_name, { timeout: 20_000 });

      // Step 6a: Clean 08_repaired.csv upload in Sales UI on Business B (isolated from mixed case!)
      await switchBusinessViaUI(page, isMobile, seed.biz_b_name);
      await expect(page.getByTestId("command-center-header")).toContainText(seed.biz_b_name, { timeout: 20_000 });
      await page.goto(`${BASE_URL}/sales`, { waitUntil: "domcontentloaded" });
      await enforceTheme(page, theme);
      await waitSplashGone(page);
      await page.getByRole("button", { name: /Upload Sales Data/i }).click();
      const s8CleanPath = path.join(OUT_DIR, "08_repaired_clean.csv");
      fs.writeFileSync(
        s8CleanPath,
        "transaction_date,product_name,quantity,unit_price,total_amount,customer_name,product_id,invoice_id\n" +
          "2026-04-02,Bolt,2,50,100,A,S1,INV1\n" +
          '2026-04-03,"Nut,large",4,50,200,B,S2,INV2\n' +
          "2026-04-04,Hinge,6,50,300,C,S3,INV3\n",
        "utf-8",
      );
      await page.locator('input[type="file"]').first().setInputFiles(s8CleanPath);
      const processCleanBtn = page.getByRole("button", { name: /Process & Validate/i });
      await expect(processCleanBtn).toBeVisible({ timeout: 15_000 });
      await processCleanBtn.click();
      await expect(page.getByTestId("sales-reconciliation-summary")).toBeVisible({ timeout: 20_000 });
      await expect(page.getByTestId("sales-reconciliation-summary")).toContainText("3 accepted + 0 duplicate + 0 held + 0 rejected = 3 source rows");
      await page.screenshot({ path: path.join(OUT_DIR, `05a-08-repaired-clean-${project}.png`), fullPage: true });
      await page.getByRole("button", { name: /Done|Close|View/i }).first().click().catch(() => undefined);
      await page.goto(`${BASE_URL}/sales`, { waitUntil: "domcontentloaded" });
      await waitSplashGone(page);
      await expect(page.locator("body")).toContainText("600", { timeout: 15_000 });
      await expect(page.locator("body")).toContainText("Nut,large", { timeout: 15_000 });

      // Step 6b: Mixed malformed+duplicate upload separately on Business A (NOT counted as clean-file proof!)
      await switchBusinessViaUI(page, isMobile, seed.biz_a_name);
      await page.goto(`${BASE_URL}/sales`, { waitUntil: "domcontentloaded" });
      await enforceTheme(page, theme);
      await waitSplashGone(page);
      await page.getByRole("button", { name: /Upload Sales Data/i }).click();
      const s8FreshPath = path.join(OUT_DIR, "s8_mixed_malformed_dup.csv");
      fs.writeFileSync(
        s8FreshPath,
        "transaction_date,invoice_id,product_name,quantity,unit_price,total_amount,customer_name\n" +
          "2026-04-02,INV-1,Widget A,2,100,200,Buyer One\n" +
          "2026-04-02,INV-1,Widget A,2,100,200,Buyer One\n" +
          "2026-04-03,INV-2,Widget B,BAD,100,100,Buyer Two\n",
        "utf-8",
      );
      await page.locator('input[type="file"]').first().setInputFiles(s8FreshPath);
      const processBtn = page.getByRole("button", { name: /Process & Validate/i });
      await expect(processBtn).toBeVisible({ timeout: 15_000 });
      await processBtn.click();
      await expect(page.getByTestId("sales-reconciliation-summary")).toBeVisible({ timeout: 20_000 });
      await expect(page.getByTestId("sales-reconciliation-summary")).toContainText("1 accepted + 1 duplicate + 0 held + 1 rejected = 3 source rows");
      await expect(page.getByTestId("sales-malformed-quality-note")).toBeVisible();
      await expect(page.getByTestId("sales-duplicate-note")).toBeVisible();
      await page.screenshot({ path: path.join(OUT_DIR, `05b-s8-mixed-reconciliation-${project}.png`), fullPage: true });

      // Step 6c: Verify R16 T01 (null -> Unavailable / ಲಭ್ಯವಿಲ್ಲ) & T02 (0% / 0%) on /sales UI in EN & KN
      if (seed.biz_t01_name && seed.biz_t02_name) {
        await switchBusinessViaUI(page, isMobile, seed.biz_t01_name);
        await page.goto(`${BASE_URL}/sales`, { waitUntil: "domcontentloaded" });
        await waitSplashGone(page);
        await expect(page.getByTestId("sales-overview-repeat-rate")).toContainText("Unavailable", { timeout: 15_000 });
        await expect(page.getByTestId("sales-overview-repeat-rate")).not.toContainText("0%");
        await page.getByRole("button", { name: /Kannada language/i }).first().click();
        await expect(page.getByTestId("sales-overview-repeat-rate")).toContainText("ಲಭ್ಯವಿಲ್ಲ", { timeout: 10_000 });
        await page.getByRole("button", { name: /Customer Intelligence/i }).click();
        await expect(page.getByTestId("customer-insights-repeat-rate")).toContainText("ಲಭ್ಯವಿಲ್ಲ", { timeout: 10_000 });
        await page.screenshot({ path: path.join(OUT_DIR, `05c-t01-kn-unavailable-${project}.png`), fullPage: true });
        await page.getByRole("button", { name: /English language/i }).first().click();
        await expect(page.getByTestId("customer-insights-repeat-rate")).toContainText("Unavailable", { timeout: 10_000 });
        await page.screenshot({ path: path.join(OUT_DIR, `05c2-t01-en-unavailable-${project}.png`), fullPage: true });

        await switchBusinessViaUI(page, isMobile, seed.biz_t02_name);
        await page.goto(`${BASE_URL}/sales`, { waitUntil: "domcontentloaded" });
        await waitSplashGone(page);
        await expect(page.getByTestId("sales-overview-repeat-rate")).toContainText("0%", { timeout: 15_000 });
        await expect(page.getByTestId("sales-overview-repeat-rate")).toContainText("2 eligible buyer", { timeout: 10_000 });
        await page.getByRole("button", { name: /Kannada language/i }).first().click();
        await expect(page.getByTestId("sales-overview-repeat-rate")).toContainText("0%", { timeout: 10_000 });
        await expect(page.getByTestId("sales-overview-repeat-rate")).toContainText("ಅರ್ಹ ಖರೀದಿದಾರರಲ್ಲಿ", { timeout: 10_000 });
        await page.getByRole("button", { name: /Customer Intelligence/i }).click();
        await expect(page.getByTestId("customer-insights-repeat-rate")).toContainText("0%", { timeout: 10_000 });
        await page.screenshot({ path: path.join(OUT_DIR, `05d-t02-kn-zero-${project}.png`), fullPage: true });
        await page.getByRole("button", { name: /English language/i }).first().click();
        await expect(page.getByTestId("customer-insights-repeat-rate")).toContainText("0%", { timeout: 10_000 });
        await page.screenshot({ path: path.join(OUT_DIR, `05d2-t02-en-zero-${project}.png`), fullPage: true });

        // Return to Business A before signing out
        await switchBusinessViaUI(page, isMobile, seed.biz_a_name);
      }

      // Step 7: Sign out as owner via UI ProfilePanel & wait for logout + redirect before ANALYST login.
      await openProfileSheet(page, isMobile);
      await Promise.all([
        page.waitForURL((u) => u.pathname === "/" || u.pathname.startsWith("/login"), { timeout: 20_000 }),
        page.waitForResponse((r) => r.url().includes("/api/v1/auth/logout"), { timeout: 20_000 }),
        page.getByRole("button", { name: /Sign out/i }).last().click(),
      ]);
      await loginUI(page, seed.analyst_email, seed.analyst_password, theme);
      await expect(page.getByTestId("command-center-header")).toContainText(seed.biz_a_name, { timeout: 20_000 });
      await page.getByTestId("weekly-cash-review-card").getByRole("button", { name: /Open Cash Workspace/i }).click();
      const wsAn = page.getByTestId("weekly-cash-workspace");
      await wsAn.getByRole("tab", { name: /Follow-Ups & Approvals/i }).click();
      await expect(wsAn.getByTestId("approval-role-notice")).toContainText(/analyst/i, { timeout: 10_000 });
      await expect(wsAn).toContainText("Pending analyst denial check");
      await wsAn.getByRole("button", { name: /Approve Draft/i }).first().click();
      await expect(wsAn.getByTestId("weekly-cash-feedback")).toContainText(/forbidden|403|does not possess/i, { timeout: 10_000 });
      await page.screenshot({ path: path.join(OUT_DIR, `06-analyst-approval-denied-${project}.png`), fullPage: true });

      // Step 8: ANALYST navigates to /assistant -> wait for real assistant ready -> submit BOTH general & cash questions!
      await page.goto(`${BASE_URL}/assistant`, { waitUntil: "domcontentloaded" });
      await enforceTheme(page, theme);
      await waitSplashGone(page);
      await expect(page.getByText(/Checking your session/i)).toHaveCount(0, { timeout: 25_000 });
      await expect(page.getByTestId("provider-status-pill")).toBeVisible({ timeout: 25_000 });
      await expect(page.getByRole("button", { name: /Sign in/i })).toHaveCount(0, { timeout: 10_000 });
      const composer = page.locator("#assistant-prompt");
      await expect(composer).toBeVisible({ timeout: 15_000 });
      await expect(composer).toBeEnabled({ timeout: 15_000 });
      await page.screenshot({ path: path.join(OUT_DIR, `07a-analyst-assistant-ready-${project}.png`), fullPage: true });

      // General question (excludes private business context by design under offline placeholder)
      const [genResp] = await Promise.all([
        page.waitForResponse(
          (r) => r.request().method() === "POST" && /\/api\/v1\/chat\/\d+\/message/.test(r.url()),
          { timeout: 30_000 },
        ),
        (async () => {
          await composer.fill("What is working capital?");
          await composer.press("Enter");
        })(),
      ]);
      expect(genResp.status()).toBe(200);
      const genJson = await genResp.json();
      const genContent = String(genJson.assistant_message?.content || "");
      expect(genContent.length).toBeGreaterThan(20);
      expect(genContent).toMatch(/General question|Private business context|working capital/i);
      expect(genContent).not.toContain(seed.biz_a_name);
      expect(genContent).not.toContain("A-101");
      await expect(page.locator("body")).toContainText(/General question|Private business context/i, { timeout: 15_000 });
      // Prompt D: Unscored empty general fallback must NOT display a misleading 0/100 badge
      const genTrustBars = page.locator('[data-testid="trust-bar"]');
      await expect(genTrustBars.last()).not.toContainText("0/100");
      await page.screenshot({ path: path.join(OUT_DIR, `07b-analyst-general-chat-${project}.png`), fullPage: true });

      // Permitted cash question (scoped deterministic cash tool + grounding validator)
      const [cashResp] = await Promise.all([
        page.waitForResponse(
          (r) => r.request().method() === "POST" && /\/api\/v1\/chat\/\d+\/message/.test(r.url()),
          { timeout: 30_000 },
        ),
        (async () => {
          await expect(composer).toBeEnabled({ timeout: 20_000 });
          await composer.fill("What is my projected Friday cash shortfall this week and which invoice needs attention?");
          await composer.press("Enter");
        })(),
      ]);
      expect(cashResp.status()).toBe(200);
      const cashJson = await cashResp.json();
      const cashContent = String(cashJson.assistant_message?.content || "");
      expect(cashContent).toMatch(/12,?000/);
      expect(cashContent).toMatch(/-₹12,?000/);
      expect(cashContent).toContain("A-101");
      expect(cashContent).toMatch(/14,?000/);
      expect(cashContent).toContain("2026-12-14T09:00:00+05:30");
      expect(cashContent).toContain("2026-12-18");
      expect(cashContent).toContain("OPEN-01");
      expect(cashContent).toContain("B-102");
      expect(cashContent).toContain("C-103");
      await expect(page.locator("body")).toContainText(/12,?000/, { timeout: 15_000 });
      await expect(page.locator("body")).toContainText("A-101", { timeout: 15_000 });
      await expect(page.locator("body")).toContainText("2026-12-18", { timeout: 15_000 });
      await expect(page.locator("body")).toContainText("C-103", { timeout: 15_000 });
      // Verify auto-scroll brought the latest assistant answer (top of bubble / Direct Answer) into view
      await page.waitForTimeout(1200);
      const scrollMetrics = await page.evaluate(() => {
        const el = document.querySelector('[data-testid="chat-messages-scroll"]') as HTMLElement | null;
        if (!el) return null;
        const bubbles = el.querySelectorAll('[data-message-role="assistant"]');
        const last = bubbles.length > 0 ? (bubbles[bubbles.length - 1] as HTMLElement) : null;
        const er = el.getBoundingClientRect();
        const lr = last ? last.getBoundingClientRect() : null;
        return {
          scrollHeight: el.scrollHeight,
          clientHeight: el.clientHeight,
          scrollTop: el.scrollTop,
          distanceFromBottom: el.scrollHeight - el.scrollTop - el.clientHeight,
          lastTop: lr ? lr.top : null,
          containerTop: er.top,
          containerBottom: er.bottom,
          lastAssistantTopInView: lr ? lr.top >= er.top - 24 && lr.top <= er.bottom - 80 : null,
        };
      });
      await page.screenshot({ path: path.join(OUT_DIR, `07c-analyst-cash-chat-${project}.png`), fullPage: true });
      await page.screenshot({ path: path.join(OUT_DIR, `07c-viewport-analyst-cash-chat-${project}.png`), fullPage: false });
      console.log("B1_SCROLL_METRICS=" + JSON.stringify(scrollMetrics));
      if (scrollMetrics && scrollMetrics.scrollHeight > scrollMetrics.clientHeight + 4) {
        expect(scrollMetrics.lastAssistantTopInView).toBe(true);
      }
      fs.writeFileSync(
        path.join(OUT_DIR, "analyst_chat_responses.json"),
        JSON.stringify(
          {
            general_status: genResp.status(),
            general_fallback_used: Boolean(genJson.assistant_message?.fallback_used),
            general_model: genJson.assistant_message?.model || genJson.session?.last_model || "",
            general_content: genContent,
            general_trust_bar_text: (await genTrustBars.last().textContent()) || "",
            cash_status: cashResp.status(),
            cash_fallback_used: Boolean(cashJson.assistant_message?.fallback_used),
            cash_model: cashJson.assistant_message?.model || cashJson.session?.last_model || "",
            cash_content: cashContent,
            cash_scroll_metrics: scrollMetrics,
          },
          null,
          2,
        ),
        "utf-8",
      );
      await page.screenshot({ path: path.join(OUT_DIR, `07c-analyst-cash-chat-${project}.png`), fullPage: true });
      await page.screenshot({ path: path.join(OUT_DIR, `07c-viewport-analyst-cash-chat-${project}.png`), fullPage: false });
    }
  });
});
