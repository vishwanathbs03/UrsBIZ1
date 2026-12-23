/**
 * R06 — Deterministic Synthetic Browser Journey (offline CI gate).
 *
 * Exercises public landing, EN/Kannada toggle, disposable user registration,
 * authenticated routes via same-origin proxy, sign-out, and sign-in without
 * requiring any pre-seeded DB or live AI provider.
 */

import { test, expect, E2E_BASE_URL, assertHealthyRoute } from "./fixtures/demo-fixture";

test.describe("R06 — synthetic CI browser journey", () => {
  test.use({ baseURL: E2E_BASE_URL });
  test.setTimeout(90_000);

  test("register synthetic user, toggle language, inspect routes, sign out and back in", async ({
    page,
    consoleSink,
  }) => {
    const serverErrors: Array<{ url: string; status: number }> = [];
    page.on("response", (res) => {
      if (res.url().includes("/api/v1/") && res.status() >= 500) {
        serverErrors.push({ url: res.url(), status: res.status() });
      }
    });

    // 1. Public home + bilingual toggle
    await page.goto(`${E2E_BASE_URL}/`, { waitUntil: "domcontentloaded" });
    await page.locator("body").waitFor({ state: "visible" });
    await assertHealthyRoute(page, "/", "UrsBiz");

    const knBtn = page.getByRole("button", { name: /Kannada language/i }).first();
    await knBtn.click();
    await expect(knBtn).toHaveAttribute("aria-pressed", "true");
    await expect(page.getByText("ಮಾದರಿ ಸಂಭಾಷಣೆ", { exact: true })).toBeVisible();
    const enBtn = page.getByRole("button", { name: /English language/i }).first();
    await enBtn.click();
    await expect(enBtn).toHaveAttribute("aria-pressed", "true");

    await expect(page.getByText("Example conversation", { exact: true })).toBeVisible();
    await expect(page.getByText("Model Confidence: 92%", { exact: true })).toHaveCount(0);

    // 2. Register disposable synthetic user
    const syntheticEmail = `ci_synth_${Date.now()}@example.com`;
    const syntheticPass = "SynthPass123!";
    await page.goto(`${E2E_BASE_URL}/register`, { waitUntil: "domcontentloaded" });
    await page.locator("#full_name").fill("CI Synthetic Owner");
    await page.locator("#email").fill(syntheticEmail);
    await page.locator("#password").fill(syntheticPass);
    await page.locator("#confirm_password").fill(syntheticPass);

    await Promise.all([
      page.waitForURL((u) => u.pathname.startsWith("/dashboard"), { timeout: 20_000 }),
      page.locator('button[type="submit"]').click(),
    ]);
    await expect(page.getByRole("main")).toBeVisible({ timeout: 15_000 });
    await assertHealthyRoute(page, "/dashboard (after register)", "Executive Command Center");

    // 3. Visit key workspace routes cleanly with zero 5xx errors
    const coreRoutes = [
      { path: "/business", title: "Business Profile" },
      { path: "/sales", title: "Sales" },
      { path: "/assistant", title: "AI Business Assistant" },
      { path: "/schemes", title: "Government Schemes" },
    ];
    for (const r of coreRoutes) {
      await page.goto(`${E2E_BASE_URL}${r.path}`, { waitUntil: "domcontentloaded" });
      await expect(page.getByRole("main")).toBeVisible({ timeout: 15_000 });
      await assertHealthyRoute(page, r.path, r.title);
    }

    // 4. Sign out (open mobile navigation drawer first when viewport hides the desktop profile button)
    const profileBtn = page.getByRole("button", { name: /Open profile panel/i });
    if (!(await profileBtn.isVisible().catch(() => false))) {
      await page.locator('button[aria-controls="mobile-drawer"]').click();
    } else {
      await profileBtn.click();
    }
    await page.getByRole("button", { name: /Sign out/i }).click();
    await page.waitForURL(
      (u) => u.pathname === "/" || u.pathname.startsWith("/login"),
      { timeout: 15_000 },
    );

    // 5. Sign back in
    await page.goto(`${E2E_BASE_URL}/login`, { waitUntil: "domcontentloaded" });
    await page.locator('input[type="email"]').fill(syntheticEmail);
    await page.locator('input[type="password"]').fill(syntheticPass);
    await Promise.all([
      page.waitForURL((u) => u.pathname.startsWith("/dashboard"), { timeout: 20_000 }),
      page.locator('button[type="submit"]').click(),
    ]);
    await expect(page.getByRole("main")).toBeVisible({ timeout: 15_000 });
    await assertHealthyRoute(page, "/dashboard (after login)", "Executive Command Center");

    expect(
      serverErrors,
      `Unexpected 5xx API responses: ${JSON.stringify(serverErrors)}`,
    ).toEqual([]);

    const unexpectedConsoleErrors = consoleSink.entries.filter(
      (e) =>
        e.type === "error" &&
        !/React DevTools|Fast Refresh|hydration|Failed to load resource.*(401|404)/i.test(
          e.text,
        ),
    );
    expect(
      unexpectedConsoleErrors,
      `Unexpected console errors: ${JSON.stringify(unexpectedConsoleErrors)}`,
    ).toEqual([]);
  });
});
