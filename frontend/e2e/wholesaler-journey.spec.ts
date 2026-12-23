import { test, expect } from "@playwright/test";
import { randomUUID } from "node:crypto";
import fs from "node:fs";
import path from "node:path";

const SHOTS_DIR = process.env.UX_SHOTS_DIR || "";
function shotName(project: string, label: string) {
  return path.join(SHOTS_DIR, `${project}-${label}.png`);
}

function readTemplateHeader(kind: string): string {
  const file = path.join(process.cwd(), "public", "templates", "cash", `${kind.toLowerCase()}.csv`);
  return fs.readFileSync(file, "utf8").trim();
}

function istToday(delta = 0): string {
  // Server uses Asia/Kolkata (+05:30)
  const ist = new Date(Date.now() + 5.5 * 3600_000 + delta * 86400_000);
  return ist.toISOString().slice(0, 10);
}

test("first-time wholesaler journey · shortfall, simulation, edge cases, switch race, EN/KN & report", async ({
  page,
  baseURL,
}, testInfo) => {
  test.skip(
    process.env.CASH_LOCAL_E2E !== "1" ||
      !baseURL ||
      !["127.0.0.1", "localhost"].includes(new URL(baseURL!).hostname),
    "Run only on a disposable local stack",
  );
  test.setTimeout(240_000);

  const api = page.request;
  const tag = randomUUID().slice(0, 8);
  const credentials = {
    email: `wholesaler-${tag}@example.com`,
    password: `TestOnly!${randomUUID()}7`,
  };
  expect((await api.post("/api/v1/auth/register", { data: { ...credentials, full_name: "Asha Wholesalers" } })).status()).toBe(201);
  expect((await api.post("/api/v1/auth/login", { data: credentials })).ok()).toBeTruthy();

  // Business A: primary fictional wholesaler
  const bizAResp = await api.post("/api/v1/business/minimal", {
    data: {
      legal_name: `Kaveri Spices Wholesale ${tag}`,
      industry: "Wholesale",
      established_year: 2021,
      employee_count: 8,
      annual_revenue: 2400000,
      revenue_currency: "INR",
    },
  });
  expect(bizAResp.status()).toBe(201);
  const bizAId: number = (await bizAResp.json()).business.id;

  const snap = async (label: string) => {
    if (SHOTS_DIR) {
      fs.mkdirSync(SHOTS_DIR, { recursive: true });
      await page.screenshot({ path: shotName(testInfo.project.name, label), fullPage: false });
    }
  };
  const noHorizontalOverflow = async (label: string) => {
    const dims = await page.evaluate(() => ({
      scrollWidth: document.documentElement.scrollWidth,
      innerWidth: window.innerWidth,
    }));
    expect(dims.scrollWidth, `Horizontal overflow at ${label}: ${JSON.stringify(dims)}`).toBeLessThanOrEqual(
      dims.innerWidth + 1,
    );
  };

  // --- 1. Missing opening balance state ---
  await page.goto("/dashboard");
  const card = page.getByTestId("weekly-cash-review-card");
  await expect(card).toBeVisible({ timeout: 20_000 });
  await expect(card).toContainText("Opening cash balance missing");
  await expect(page.getByText("UrsBiz initializing")).toHaveCount(0, { timeout: 10_000 });
  await noHorizontalOverflow("missing-opening");
  await snap("01-missing-opening");

  // Open Cash Workspace and verify all 5 templates match public/templates/cash/*.csv
  await card.getByRole("button", { name: /Open Cash Workspace/ }).click();
  const ws = page.getByTestId("weekly-cash-workspace");
  const feedback = page.getByTestId("weekly-cash-feedback");
  await expect(ws).toBeVisible();

  const postCsv = async (kind: string, rows: string[]) => {
    const header = readTemplateHeader(kind);
    await ws.getByLabel("Cash import type").selectOption(kind);
    await ws.locator('input[type="file"]').setInputFiles({
      name: `${kind.toLowerCase()}.csv`,
      mimeType: "text/csv",
      buffer: Buffer.from(`${header}\n${rows.join("\n")}\n`),
    });
    await ws.getByRole("button", { name: "Preview", exact: true }).click();
    await expect(feedback).toContainText("0 issue", { timeout: 15_000 });
    await ws.getByRole("button", { name: "Confirm Import" }).click();
    await expect(feedback).toContainText(`Confirmed ${kind}`, { timeout: 15_000 });
  };

  // Compute server IST today
  const briefInit = await (await api.get(`/api/v1/finance/daily-brief?business_id=${bizAId}`)).json();
  const today = briefInit.as_of as string;
  const day = (delta: number) =>
    new Date(Date.parse(today + "T00:00:00Z") + delta * 86_400_000).toISOString().slice(0, 10);

  // --- 2. Import using the real CSV templates ---
  // Opening cash: ₹48,000
  await postCsv("OPENING_CASH", [`${day(0)}T09:00:00+05:30,INR,48000.00,OPEN-WH-1,Owner confirmed bank balance`]);

  // Customer invoices: two buyers with the SAME NAME ("Sri Ganesh Traders", distinct buyer_id!),
  // one invoice with ₹24,000 promised payment, one disputed invoice, and one older receipt target.
  await postCsv("OPEN_BILLS", [
    `INV-240,${"Sri Ganesh Traders"},${day(-5)},${day(-1)},24000.00,OPEN,Verify receipt,BUYER-NORTH`,
    `INV-DISP,${"Sri Ganesh Traders"},${day(-6)},${day(-2)},6000.00,DISPUTED,Hold - damaged crate,BUYER-SOUTH`,
    `INV-OLD,${"Lakshmi Mart"},${day(-10)},${day(-4)},5000.00,OPEN,Already in opening,BUYER-EAST`,
  ]);

  // Older receipt ALREADY included in opening cash (must NOT raise cash!)
  await postCsv("CLEARED_ALLOCATIONS", [`REC-OLD,INV-OLD,${day(-3)},5000.00,YES`]);

  // Upcoming obligations: ₹45,000 supplier bill (day +2) + ₹25,000 payroll (day +4) => shortfall ₹22,000
  await postCsv("OBLIGATIONS", [
    `SUP-45,Spice Mills Supplier Bill,${day(2)},45000.00,CONFIRMED`,
    `PAY-25,Payroll total,${day(4)},25000.00,CONFIRMED`,
  ]);

  // Promised customer payment: ₹24,000 on day +3 (MUST NOT increase actual cash!)
  await postCsv("PROMISES", [`PROM-24,INV-240,${day(3)},24000.00,OPEN`]);

  // --- 3. Verify ₹22,000 shortfall & inspect source records ---
  const reviewBefore = await (await api.get("/api/v1/finance/weekly-review")).json();
  expect(reviewBefore.opening).toBe("48000.00");
  expect(reviewBefore.first_gap).toEqual({ day: day(4), amount: "22000.00" });
  expect(reviewBefore.promises_excluded).toContain("PROM-24");
  expect(reviewBefore.opening_includes_receipts).toContain("REC-OLD");
  expect(reviewBefore.contact_holds).toContain("INV-DISP");

  await expect(card.getByTestId("weekly-first-gap-tile")).toContainText("₹22,000.00");
  await expect(card.getByTestId("weekly-first-gap-tile")).toContainText(day(4));
  await card.getByRole("button", { name: /Inspect evidence & daily schedule/ }).click();
  await expect(card).toContainText("Opening balance");
  await expect(card).not.toContainText("ACTUAL_OPENING");
  await expect(card).toContainText("SUP-45");
  await expect(card).toContainText("PAY-25");
  await expect(card).toContainText("PROM-24");
  await expect(card).toContainText("REC-OLD");
  // Verify the negative closing balance is visible within the card without horizontal clipping (even on 390px mobile)
  const cardBox = await card.boundingBox();
  const closingBox = await card.getByRole("cell", { name: "−₹22,000.00" }).first().boundingBox();
  expect(cardBox && closingBox).toBeTruthy();
  expect(closingBox!.x + closingBox!.width).toBeLessThanOrEqual(cardBox!.x + cardBox!.width + 2);
  await noHorizontalOverflow("shortfall-card");
  await snap("02-shortfall-evidence");

  // --- 4. Verify promise + completed follow-up NEVER increase actual cash ---
  await ws.getByRole("tab", { name: /Follow-Ups & Approvals/ }).click();
  await ws.getByLabel("Follow-up invoice ref").fill("INV-240");
  await ws.getByLabel("Completed check note").fill("Buyer promised bank transfer");
  await ws.getByRole("button", { name: "Log Completed Check" }).click();
  await expect(feedback).toContainText("₹0.00");
  const reviewAfterCheck = await (await api.get("/api/v1/finance/weekly-review")).json();
  expect(reviewAfterCheck.first_gap).toEqual({ day: day(4), amount: "22000.00" });
  expect(reviewAfterCheck.projected_close[4]).toBe("-22000.00");

  // --- 5. Same-name buyers & disputed invoice in Invoices & Receipts ---
  await ws.getByRole("tab", { name: /Invoices & Receipts/ }).click();
  const row240 = ws.getByRole("row").filter({ hasText: "INV-240" });
  const rowDisp = ws.getByRole("row").filter({ hasText: "INV-DISP" });
  await expect(row240).toContainText("Sri Ganesh Traders");
  await expect(row240).toContainText("BUYER-NORTH");
  await expect(rowDisp).toContainText("Sri Ganesh Traders");
  await expect(rowDisp).toContainText("BUYER-SOUTH");
  await expect(rowDisp).toContainText("DISPUTED");
  const wsBox = await ws.boundingBox();
  const dispBox = await rowDisp.getByText("DISPUTED").boundingBox();
  expect(wsBox && dispBox).toBeTruthy();
  expect(dispBox!.x + dispBox!.width).toBeLessThanOrEqual(wsBox!.x + wsBox!.width + 2);
  await noHorizontalOverflow("invoices-same-name");
  await snap("03-invoices-same-name-buyers");

  // --- 6. Jump directly via "Simulate a payment" shortcut & simulate ₹24,000 on day +3 -> ₹2,000 surplus! ---
  await card.getByRole("button", { name: /Simulate a payment/ }).click();
  const sim = ws.getByTestId("cash-simulator");
  await expect(sim).toBeVisible();
  await expect(sim.getByTestId("case-0")).toContainText("−₹22,000.00");
  await sim.getByTestId("sim-receipt").fill("24000");
  await sim.getByTestId("sim-expected").selectOption("3"); // day +3
  await expect(sim.getByTestId("case-0")).toContainText("₹2,000.00");
  await expect(sim.getByTestId("case-0")).toContainText("Reserve maintained");
  await expect(sim.getByTestId("case-2")).toContainText("−₹22,000.00");
  await noHorizontalOverflow("cash-simulator");
  await snap("04-simulator-2000-surplus");

  // Verify actual backend forecast did NOT change from simulation
  expect((await (await api.get("/api/v1/finance/weekly-review")).json()).projected_close[4]).toBe("-22000.00");

  // --- 7. Verify Outcomes keeps older receipt REC-OLD separate (₹0 new cash) ---
  await ws.getByRole("tab", { name: /Outcomes/ }).click();
  const balances = ws.getByRole("region", { name: /Receipt balances|ರಸೀದಿ ಬಾಕಿಗಳು/ });
  await expect(balances.getByRole("region", { name: /Already in opening cash|ಆರಂಭಿಕ ನಗದಿನಲ್ಲಿ ಸೇರಿದೆ/ })).toContainText("₹5,000.00");
  const outcomes = await (await api.get("/api/v1/finance/outcomes")).json();
  expect(outcomes.receipt_cash_inr).toBe("0.00");
  expect(outcomes.receipt_breakdown.opening.received_inr).toBe("5000.00");

  // --- 8. Check Weekly Insights screen & downloaded report (EN) ---
  await ws.getByRole("tab", { name: /Weekly Insights|ವಾರದ ವಿಶ್ಲೇಷಣೆ/ }).click();
  const insights = ws.getByTestId("weekly-insights");
  await expect(insights.getByTestId("insight-cash")).toContainText("₹22,000.00");
  await expect(insights.getByTestId("insight-cash")).toContainText(day(4));
  const dlEn = page.waitForEvent("download");
  await insights.getByRole("button", { name: /Save report|ವರದಿ ಉಳಿಸಿ/ }).click();
  const savedEn = await dlEn;
  const textEn = fs.readFileSync(await savedEn.path(), "utf8");
  expect(textEn).toContain("₹22,000.00");
  expect(textEn).toContain(day(4));
  expect(textEn).not.toContain(credentials.email);
  await noHorizontalOverflow("insights-en");

  // --- 9. Switch to Kannada and check card, tabs, screen + downloaded report agreement ---
  await page.getByRole("button", { name: "Kannada language (ಕನ್ನಡ)" }).click();
  await expect(card).toContainText("ವಾರದ ನಗದು ಪರಿಶೀಲನೆ");
  await expect(card.getByTestId("weekly-first-gap-tile")).toContainText("₹22,000.00");
  await expect(ws.getByRole("tab", { name: "ಆಮದುಗಳು" })).toBeVisible();
  await expect(ws.getByRole("tab", { name: "ಬಿಲ್ ಮತ್ತು ರಸೀದಿಗಳು" })).toBeVisible();
  await expect(ws.getByRole("tab", { name: "ಫಲಿತಾಂಶಗಳು" })).toBeVisible();
  await expect(insights.getByTestId("insight-cash")).toContainText("ಮೊದಲ ಕೊರತೆ");
  await expect(insights.getByTestId("insight-cash")).toContainText("₹22,000.00");
  await expect(insights.getByTestId("insight-cash")).toContainText(day(4));
  const dlKn = page.waitForEvent("download");
  await insights.getByRole("button", { name: "ವರದಿ ಉಳಿಸಿ" }).click();
  const savedKn = await dlKn;
  expect(savedKn.suggestedFilename()).toContain("-kn.txt");
  const textKn = fs.readFileSync(await savedKn.path(), "utf8");
  expect(textKn).toContain("ಮೊದಲ ಕೊರತೆ");
  expect(textKn).toContain("₹22,000.00");
  expect(textKn).toContain(day(4));
  await noHorizontalOverflow("insights-kn");
  await snap("05-kannada-insights");

  // Switch back to EN for business-switch test
  await page.getByRole("button", { name: "English language" }).click();
  await expect(insights.getByTestId("insight-cash")).toContainText("First shortfall");

  // --- 10. Business B + switch while a request is in flight! ---
  const bizBResp = await api.post("/api/v1/business/minimal", {
    data: {
      legal_name: `Deccan Oils Ltd ${tag}`,
      industry: "Wholesale",
      established_year: 2022,
      employee_count: 4,
      annual_revenue: 900000,
      revenue_currency: "INR",
    },
  });
  expect(bizBResp.status()).toBe(201);
  const bizBId: number = (await bizBResp.json()).business.id;
  // Return active business back to A for the loading-race test
  await api.patch("/api/v1/auth/me", { data: { active_business_id: bizAId } });

  await page.goto("/dashboard");
  await expect(page.getByTestId("weekly-cash-review-card")).toContainText("₹22,000.00", { timeout: 20_000 });

  // Delay Business A's weekly-review response to simulate switching businesses mid-flight
  let releaseStale!: () => void;
  const staleGate = new Promise<void>((res) => {
    releaseStale = res;
  });
  let interceptedA = false;
  await page.route("**/api/v1/finance/weekly-review*", async (route) => {
    const reqUrl = new URL(route.request().url());
    if (!interceptedA && reqUrl.searchParams.get("business_id") === String(bizAId)) {
      interceptedA = true;
      await staleGate;
      await route
        .fulfill({
          status: 200,
          contentType: "application/json",
          body: JSON.stringify({ ...reviewBefore, business_id: bizAId }),
        })
        .catch(() => {});
      return;
    }
    await route.continue();
  });

  // Load dashboard for Business A (request stays in flight), then switch via UI (/business) or reload into Business B
  const bizAReq = page.waitForRequest(
    (r) => r.url().includes("/api/v1/finance/weekly-review") && r.url().includes(`business_id=${bizAId}`),
  );
  await page.goto("/dashboard");
  await bizAReq;
  const switched = await api.patch("/api/v1/auth/me", { data: { active_business_id: bizBId } });
  expect(switched.ok()).toBeTruthy();
  expect((await api.get(`/api/v1/finance/weekly-review?business_id=${bizAId}`)).status()).toBe(409);
  await page.goto("/dashboard");
  releaseStale();
  await page.unroute("**/api/v1/finance/weekly-review*");
  // Business B has NO opening balance — MUST NOT show Business A's ₹22,000.00 shortfall!
  await expect(page.getByTestId("weekly-cash-review-card")).toContainText("Opening cash balance missing", {
    timeout: 15_000,
  });
  await expect(page.getByTestId("weekly-cash-review-card")).not.toContainText("₹22,000.00");
  await noHorizontalOverflow("after-business-switch");
  await snap("06-business-b-no-leak");
});
