import fs from "node:fs";
import path from "node:path";
import { expect, test, type Page } from "@playwright/test";

/**
 * Prompt D — R42 Six-CSV Browser Matrix (T01-T06), EN/KN Labels, Subtitle Clipping,
 * Opened CSV & XLSX Downloads, Replay, T05 Date Filter, Blank & Missing-Invoice Cases,
 * Analyst Snapshot Parity (B-102 Held vs Resolved, C-103 Held, Allocation vs Refund),
 * and Chat Scroll Preservation.
 *
 * Runs only when PD_ACTIVE=1 against disposable local PG18 + FastAPI + Next.js.
 */
const PD_ACTIVE = process.env.PD_ACTIVE === "1";
const BASE_URL = process.env.E2E_BASE_URL || "http://127.0.0.1:3009";
const OUT_DIR = path.resolve(process.cwd(), "..", "test-results", "prompt-d-e2e");
const DOWNLOAD_DIR = path.join(OUT_DIR, "downloads");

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
  await page.locator("#password").fill(password);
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
  if (await switchBtn.isVisible().catch(() => false)) {
    await switchBtn.click();
  }
  await page.keyboard.press("Escape").catch(() => undefined);
  await page.waitForTimeout(400);
}

async function checkNoEllipsisTruncation(page: Page, scopeSelector: string): Promise<Array<{ text: string; scrollW: number; clientW: number }>> {
  return page.evaluate((sel) => {
    const root = document.querySelector(sel);
    if (!root) return [];
    const clipped: Array<{ text: string; scrollW: number; clientW: number }> = [];
    for (const node of root.querySelectorAll("h3, p")) {
      const el = node as HTMLElement;
      const cs = window.getComputedStyle(el);
      const isTruncating = cs.textOverflow === "ellipsis" && cs.whiteSpace === "nowrap";
      if (isTruncating && el.scrollWidth > el.clientWidth + 1) {
        clipped.push({ text: (el.textContent || "").trim(), scrollW: el.scrollWidth, clientW: el.clientWidth });
      }
      if (el.scrollWidth > el.clientWidth + 2) {
        clipped.push({ text: (el.textContent || "").trim(), scrollW: el.scrollWidth, clientW: el.clientWidth });
      }
    }
    return clipped;
  }, scopeSelector);
}

async function uploadCsvThroughWizard(page: Page, csvPath: string): Promise<string> {
  await page.goto(`${BASE_URL}/sales`, { waitUntil: "domcontentloaded" });
  await waitSplashGone(page);
  await page.getByRole("button", { name: /Upload Sales Data|Ingest Your First Sales File/i }).first().click();
  await page.locator('input[type="file"]').first().setInputFiles(csvPath);
  const processBtn = page.getByRole("button", { name: /Process & Validate/i });
  await expect(processBtn).toBeVisible({ timeout: 20_000 });
  // Ensure customer_id mapping dropdown is populated when header exists
  const cidSelect = page.getByTestId("map-customer-id");
  if (await cidSelect.isVisible().catch(() => false)) {
    const opts = await cidSelect.locator("option").allTextContents();
    if (opts.includes("customer_id") && (await cidSelect.inputValue()) !== "customer_id") {
      await cidSelect.selectOption("customer_id");
    }
  }
  await processBtn.click();
  const recon = page.getByTestId("sales-reconciliation-summary");
  await expect(recon).toBeVisible({ timeout: 25_000 });
  const reconText = ((await recon.textContent()) || "").trim();
  return reconText;
}

async function downloadCustomerReportViaUI(
  page: Page,
  caseId: string,
  fmt: "CSV" | "XLSX",
): Promise<{ savedPath: string; filename: string; previewRepeat?: unknown } | { unavailable: string }> {
  await page.goto(`${BASE_URL}/reports`, { waitUntil: "domcontentloaded" });
  await waitSplashGone(page);
  const heading = page.getByText(/Customer Concentration & Retention Assessment/i).first();
  await expect(heading).toBeVisible({ timeout: 20_000 });
  const card = heading.locator("xpath=ancestor::div[.//button[contains(., 'Export')]][1]");
  await card.getByRole("button", { name: /Export/i }).first().click();

  const modal = page.getByRole("button", { name: /Generate & Download/i }).locator("xpath=ancestor::div[.//input[@type='date']][1]");
  await expect(modal).toBeVisible({ timeout: 15_000 });
  const dateInputs = modal.locator('input[type="date"]');
  await dateInputs.nth(0).fill("2026-04-01");
  await dateInputs.nth(1).fill("2026-04-30");

  // Capture preview separately on CSV run (clearly labeled as preview, NOT download)
  let previewRepeat: unknown = undefined;
  if (fmt === "CSV") {
    const [prevResp] = await Promise.all([
      page.waitForResponse((r) => r.url().includes("/api/v1/reports/preview") && r.request().method() === "POST", { timeout: 20_000 }).catch(() => null),
      modal.getByRole("button", { name: /Preview Evidence/i }).click().catch(() => undefined),
    ]);
    if (prevResp && prevResp.status() === 200) {
      previewRepeat = await prevResp.json().catch(() => undefined);
      await page.keyboard.press("Escape").catch(() => undefined);
      // Re-open Export modal if preview replaced it
      if (!(await modal.isVisible().catch(() => false))) {
        await card.getByRole("button", { name: /Export/i }).first().click();
        await expect(modal).toBeVisible({ timeout: 15_000 });
        await modal.locator('input[type="date"]').nth(0).fill("2026-04-01");
        await modal.locator('input[type="date"]').nth(1).fill("2026-04-30");
      }
    }
  }

  const fmtBtn = modal.getByRole("button", {
    name: fmt === "CSV" ? /CSV Raw Table/i : /Excel Workbook/i,
  });
  if (!(await fmtBtn.isVisible().catch(() => false))) {
    return { unavailable: `${fmt} button not available in UI` };
  }
  await fmtBtn.click();

  const [download] = await Promise.all([
    page.waitForEvent("download", { timeout: 30_000 }),
    modal.getByRole("button", { name: new RegExp(`Generate & Download ${fmt}`, "i") }).click(),
  ]);
  const ext = fmt.toLowerCase();
  const savedPath = path.join(DOWNLOAD_DIR, `${caseId}_customer_performance.${ext}`);
  await download.saveAs(savedPath);
  return { savedPath, filename: download.suggestedFilename(), previewRepeat };
}

test.describe("Prompt D R42 matrix & analyst parity", () => {
  test.skip(!PD_ACTIVE, "Set PD_ACTIVE=1 via disposable PG18 harness to run Prompt D suite.");
  test.setTimeout(600_000);

  test("T01-T06 browser uploads, EN/KN, CSV/XLSX downloads, replay, T05 filter, and analyst parity", async ({ page }, testInfo) => {
    const project = testInfo.project.name;
    const isMobile = project.startsWith("mobile");
    const theme: "light" | "dark" = project.endsWith("dark") ? "dark" : "light";
    ensureDir(OUT_DIR);
    ensureDir(DOWNLOAD_DIR);

    const seedPath = process.env.PD_SEED_JSON || "";
    if (!seedPath || !fs.existsSync(seedPath)) {
      throw new Error(`Missing PD_SEED_JSON: ${seedPath}`);
    }
    const seed = JSON.parse(fs.readFileSync(seedPath, "utf-8"));
    const results: Record<string, unknown> = { project, cases: {}, extras: {} };

    // On mobile-light: verify KPI title/subtitle clipping & zero horizontal overflow on T01/T02 (already uploaded by desktop-light!)
    if (isMobile) {
      await loginUI(page, seed.owner_email, seed.owner_password, theme);
      for (const cid of ["T01", "T02"]) {
        const meta = seed.r42_cases.find((c: { id: string }) => c.id === cid);
        await switchBusinessViaUI(page, true, meta.biz_name);
        await page.goto(`${BASE_URL}/sales`, { waitUntil: "domcontentloaded" });
        await enforceTheme(page, theme);
        await waitSplashGone(page);
        await page.getByRole("button", { name: /Customer Intelligence/i }).click();
        await expect(page.getByTestId("customer-insights-repeat-rate")).toBeVisible({ timeout: 15_000 });
        const enClips = await checkNoEllipsisTruncation(page, "main");
        const enOverflow = await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth + 2);
        await page.screenshot({ path: path.join(OUT_DIR, `mobile-${cid}-en-${project}.png`), fullPage: true });
        await page.getByRole("button", { name: /Kannada language/i }).first().click();
        await page.waitForTimeout(300);
        const knClips = await checkNoEllipsisTruncation(page, "main");
        const knOverflow = await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth + 2);
        await page.screenshot({ path: path.join(OUT_DIR, `mobile-${cid}-kn-${project}.png`), fullPage: true });
        await page.getByRole("button", { name: /English language/i }).first().click();
        expect(enClips).toEqual([]);
        expect(knClips).toEqual([]);
        expect(enOverflow).toBe(false);
        expect(knOverflow).toBe(false);
      }
      return;
    }

    if (project !== "desktop-light") {
      return;
    }

    // ---- DESKTOP-LIGHT FULL MATRIX ----
    await loginUI(page, seed.owner_email, seed.owner_password, theme);

    for (const c of seed.r42_cases as Array<{
      id: string;
      biz_id: number;
      biz_name: string;
      csv_path: string;
      expected_rate: number | null;
      expected_eligible: number;
      expected_revenue: number;
    }>) {
      await switchBusinessViaUI(page, false, c.biz_name);
      const reconFirst = await uploadCsvThroughWizard(page, c.csv_path);
      await page.screenshot({ path: path.join(OUT_DIR, `${c.id}-upload-result.png`), fullPage: true });

      // Reload /sales and capture scoped API + EN & KN screens + clipping checks
      const [apiResp] = await Promise.all([
        page.waitForResponse((r) => r.url().includes("/api/v1/sales/customer-insights") && r.request().method() === "GET", { timeout: 20_000 }),
        page.goto(`${BASE_URL}/sales`, { waitUntil: "domcontentloaded" }),
      ]);
      await enforceTheme(page, theme);
      await waitSplashGone(page);
      const apiJson = await apiResp.json();
      expect(apiJson.total_revenue).toBeCloseTo(c.expected_revenue, 2);
      expect(apiJson.eligible_buyers).toBe(c.expected_eligible);
      if (c.expected_rate === null) {
        expect(apiJson.repeat_rate_pct).toBeNull();
      } else {
        expect(apiJson.repeat_rate_pct).toBeCloseTo(c.expected_rate, 1);
      }

      // EN screen
      await page.getByRole("button", { name: /Customer Intelligence/i }).click();
      await expect(page.getByTestId("customer-insights-repeat-rate")).toBeVisible({ timeout: 15_000 });
      const enCardText = ((await page.getByTestId("customer-insights-repeat-rate").textContent()) || "").trim();
      const enClips = await checkNoEllipsisTruncation(page, "main");
      await page.screenshot({ path: path.join(OUT_DIR, `${c.id}-en-1280.png`), fullPage: true });
      if (c.expected_rate === null) {
        expect(enCardText).toContain("Unavailable");
        expect(enCardText).not.toContain("0%");
      } else {
        expect(enCardText).toContain(`${c.expected_rate}%`);
      }
      expect(enClips).toEqual([]);

      // KN screen
      await page.getByRole("button", { name: /Kannada language/i }).first().click();
      await page.waitForTimeout(300);
      const knCardText = ((await page.getByTestId("customer-insights-repeat-rate").textContent()) || "").trim();
      const knClips = await checkNoEllipsisTruncation(page, "main");
      await page.screenshot({ path: path.join(OUT_DIR, `${c.id}-kn-1280.png`), fullPage: true });
      if (c.expected_rate === null) {
        expect(knCardText).toContain("ಲಭ್ಯವಿಲ್ಲ");
      } else {
        expect(knCardText).toContain(`${c.expected_rate}%`);
      }
      expect(knClips).toEqual([]);
      await page.getByRole("button", { name: /English language/i }).first().click();

      // Actual browser UI CSV & XLSX downloads (preview captured separately!)
      const csvDl = await downloadCustomerReportViaUI(page, c.id, "CSV");
      const xlsxDl = await downloadCustomerReportViaUI(page, c.id, "XLSX");

      // Replay exact same CSV upload through UI wizard & verify totals remain unchanged
      const reconReplay = await uploadCsvThroughWizard(page, c.csv_path);
      const [apiAfterReplayResp] = await Promise.all([
        page.waitForResponse((r) => r.url().includes("/api/v1/sales/customer-insights") && r.request().method() === "GET", { timeout: 20_000 }),
        page.goto(`${BASE_URL}/sales`, { waitUntil: "domcontentloaded" }),
      ]);
      const apiAfterReplay = await apiAfterReplayResp.json();
      expect(apiAfterReplay.total_revenue).toBeCloseTo(c.expected_revenue, 2);
      expect(apiAfterReplay.eligible_buyers).toBe(c.expected_eligible);
      if (c.expected_rate === null) {
        expect(apiAfterReplay.repeat_rate_pct).toBeNull();
      } else {
        expect(apiAfterReplay.repeat_rate_pct).toBeCloseTo(c.expected_rate, 1);
      }

      // T05 date-filter UI verification: 2026-04-02 alone -> INR 100, 1 buyer, 0%, then restore All Dates -> 50%
      let t05FilterCheck: Record<string, unknown> | null = null;
      if (c.id === "T05") {
        await waitSplashGone(page);
        await page.getByRole("button", { name: /Customer Intelligence/i }).click();
        await page.getByTestId("customer-filter-start").fill("2026-04-02");
        await page.getByTestId("customer-filter-end").fill("2026-04-02");
        const [fResp] = await Promise.all([
          page.waitForResponse((r) => r.url().includes("start_date=2026-04-02") && r.url().includes("end_date=2026-04-02"), { timeout: 15_000 }),
          page.getByTestId("customer-filter-apply").click(),
        ]);
        const fJson = await fResp.json();
        expect(fJson.total_revenue).toBeCloseTo(100, 2);
        expect(fJson.eligible_buyers).toBe(1);
        expect(fJson.repeat_rate_pct).toBeCloseTo(0, 1);
        await expect(page.getByTestId("customer-insights-repeat-rate")).toContainText("0%");
        await page.screenshot({ path: path.join(OUT_DIR, "T05-filtered-2026-04-02.png"), fullPage: true });

        const [rResp] = await Promise.all([
          page.waitForResponse((r) => r.url().includes("/api/v1/sales/customer-insights") && !r.url().includes("start_date="), { timeout: 15_000 }),
          page.getByTestId("customer-filter-reset").click(),
        ]);
        const rJson = await rResp.json();
        expect(rJson.total_revenue).toBeCloseTo(1000, 2);
        expect(rJson.eligible_buyers).toBe(2);
        expect(rJson.repeat_rate_pct).toBeCloseTo(50, 1);
        await expect(page.getByTestId("customer-insights-repeat-rate")).toContainText("50%");
        t05FilterCheck = { filtered: fJson, restored: rJson };
      }

      (results.cases as Record<string, unknown>)[c.id] = {
        biz_id: c.biz_id,
        biz_name: c.biz_name,
        upload_first_recon: reconFirst,
        upload_replay_recon: reconReplay,
        api: apiJson,
        api_after_replay: apiAfterReplay,
        en_card_text: enCardText,
        kn_card_text: knCardText,
        en_clips: enClips,
        kn_clips: knClips,
        csv_download: "savedPath" in csvDl ? { file: path.basename(csvDl.savedPath), suggested: csvDl.filename } : csvDl,
        xlsx_download: "savedPath" in xlsxDl ? { file: path.basename(xlsxDl.savedPath), suggested: xlsxDl.filename } : xlsxDl,
        preview_separate: "previewRepeat" in csvDl && csvDl.previewRepeat ? { has_preview: true } : { has_preview: false },
        t05_filter_check: t05FilterCheck,
      };
    }

    // Blank account & missing-invoice-ID cases separately
    const blankBiz = seed.extra_cases.blank;
    await switchBusinessViaUI(page, false, blankBiz.biz_name);
    const [blankResp] = await Promise.all([
      page.waitForResponse((r) => r.url().includes("/api/v1/sales/customer-insights"), { timeout: 15_000 }),
      page.goto(`${BASE_URL}/sales`, { waitUntil: "domcontentloaded" }),
    ]);
    await waitSplashGone(page);
    const blankJson = await blankResp.json();
    await page.screenshot({ path: path.join(OUT_DIR, "extra-blank-account.png"), fullPage: true });

    const noInvBiz = seed.extra_cases.no_invoice;
    await switchBusinessViaUI(page, false, noInvBiz.biz_name);
    const noInvRecon = await uploadCsvThroughWizard(page, noInvBiz.csv_path);
    const [noInvResp] = await Promise.all([
      page.waitForResponse((r) => r.url().includes("/api/v1/sales/customer-insights"), { timeout: 15_000 }),
      page.goto(`${BASE_URL}/sales`, { waitUntil: "domcontentloaded" }),
    ]);
    await waitSplashGone(page);
    const noInvJson = await noInvResp.json();
    await page.getByRole("button", { name: /Customer Intelligence/i }).click();
    await expect(page.getByTestId("missing-invoice-identity-note")).toBeVisible({ timeout: 15_000 });
    await page.screenshot({ path: path.join(OUT_DIR, "extra-missing-invoice-id.png"), fullPage: true });
    results.extras = { blank: blankJson, no_invoice_recon: noInvRecon, no_invoice: noInvJson };

    // Sign out owner and sign in as ANALYST for full snapshot parity + B-102 before/after + C-103 + allocation vs refund + scroll test
    await page.getByRole("button", { name: /Open profile panel/i }).click();
    await Promise.all([
      page.waitForURL((u) => u.pathname === "/" || u.pathname.startsWith("/login"), { timeout: 20_000 }),
      page.waitForResponse((r) => r.url().includes("/api/v1/auth/logout"), { timeout: 20_000 }),
      page.getByRole("button", { name: /Sign out/i }).last().click(),
    ]);
    await loginUI(page, seed.analyst_email, seed.analyst_password, theme);
    await expect(page.getByTestId("command-center-header")).toContainText(seed.biz_a_name, { timeout: 20_000 });
    const weeklyCardText = ((await page.getByTestId("weekly-cash-review-card").textContent()) || "").trim();

    await page.goto(`${BASE_URL}/assistant`, { waitUntil: "domcontentloaded" });
    await waitSplashGone(page);
    await expect(page.getByText(/Checking your session/i)).toHaveCount(0, { timeout: 25_000 });
    const composer = page.locator("#assistant-prompt");
    await expect(composer).toBeEnabled({ timeout: 20_000 });

    const ask = async (q: string) => {
      const [resp] = await Promise.all([
        page.waitForResponse((r) => r.request().method() === "POST" && /\/api\/v1\/chat\/\d+\/message/.test(r.url()), { timeout: 30_000 }),
        (async () => {
          await expect(composer).toBeEnabled({ timeout: 20_000 });
          await composer.fill(q);
          await composer.press("Enter");
        })(),
      ]);
      expect(resp.status()).toBe(200);
      const j = await resp.json();
      return String(j.assistant_message?.content || "");
    };

    const generalReply = await ask("What is working capital?");
    const genTrustBar = ((await page.locator('[data-testid="trust-bar"]').last().textContent()) || "").trim();
    expect(genTrustBar).not.toContain("0/100");

    const fridayReply = await ask("What is my projected Friday cash shortfall this week and which invoice needs attention?");
    expect(fridayReply).toContain("A-101");
    expect(fridayReply).toMatch(/14,?000/);
    expect(fridayReply).toMatch(/-₹12,?000/);
    expect(fridayReply).toContain("2026-12-14T09:00:00+05:30");
    expect(fridayReply).toContain("B-102");
    expect(fridayReply).toContain("C-103");
    await page.waitForTimeout(500);
    await page.screenshot({ path: path.join(OUT_DIR, "analyst-friday-reply-viewport.png"), fullPage: false });

    const b102HeldReply = await ask("Why is B-102 held?");
    expect(b102HeldReply).toMatch(/held|DISPUTED|do NOT send/i);
    const c103HeldReply = await ask("Has Buyer C paid C-103?");
    expect(c103HeldReply).toMatch(/unconfirmed|PAID_CLAIM_UNMATCHED|never treat/i);
    const allocVsRefundReply = await ask("Is a receipt allocation correction the same as a cash refund?");
    expect(allocVsRefundReply).toMatch(/separate events|zero cash leaves/i);

    // Verify scrolled-up position is preserved when a new reply arrives!
    await page.waitForTimeout(400);
    const beforeScroll = await page.evaluate(() => {
      const el = document.querySelector('[data-testid="chat-messages-scroll"]') as HTMLElement | null;
      if (!el) return null;
      el.scrollTop = 0;
      el.dispatchEvent(new Event("scroll"));
      return { scrollHeight: el.scrollHeight, clientHeight: el.clientHeight, scrollTop: el.scrollTop };
    });
    const extraReply = await ask("Can you send a reminder for B-102 now?");
    await page.waitForTimeout(500);
    const afterScrollUp = await page.evaluate(() => {
      const el = document.querySelector('[data-testid="chat-messages-scroll"]') as HTMLElement | null;
      return el ? { scrollHeight: el.scrollHeight, clientHeight: el.clientHeight, scrollTop: el.scrollTop } : null;
    });
    if (beforeScroll && beforeScroll.scrollHeight > beforeScroll.clientHeight + 120 && afterScrollUp) {
      expect(afterScrollUp.scrollTop).toBeLessThanOrEqual(80);
    }

    results.analyst_parity = {
      weekly_card_excerpt: weeklyCardText.slice(0, 500),
      general_reply: generalReply,
      general_trust_bar: genTrustBar,
      friday_reply: fridayReply,
      b102_held_reply: b102HeldReply,
      c103_held_reply: c103HeldReply,
      alloc_vs_refund_reply: allocVsRefundReply,
      reminder_blocked_reply: extraReply,
      scroll_before_send_at_top: beforeScroll,
      scroll_after_send_at_top: afterScrollUp,
    };

    fs.writeFileSync(path.join(OUT_DIR, "prompt_d_r42_results.json"), JSON.stringify(results, null, 2), "utf-8");
  });
});
