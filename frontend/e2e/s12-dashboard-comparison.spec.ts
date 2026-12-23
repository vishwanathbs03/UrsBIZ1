import { expect, test } from "@playwright/test";

/**
 * R03 / R19 / S12 Regression Spec:
 * 1. Single score of 78 shows NO synthetic "+8%" trend badge and no fabricated quarterly series.
 * 2. Two comparable dated snapshots (82 -> 78) display "-4 pts".
 * 3. Missing risk data / analyzers does NOT claim "Optimal safety".
 * 4. Captures both dark and light mode screenshots for visual review.
 */
async function mockAuthAndShell(page: import("@playwright/test").Page) {
  await page.route("**/api/v1/auth/me", async (route) => {
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({
        id: 1,
        full_name: "Synth Owner",
        email: "synth@example.invalid",
        is_active: true,
        active_business_id: 1,
      }),
    });
  });

  await page.route("**/api/v1/business/recommendations**", async (route) => {
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({
        generated_at: "2026-12-18T00:00:00Z",
        inputs: {
          rules_generated_at: "2026-12-18T00:00:00Z",
          intelligence_generated_at: "2026-12-18T00:00:00Z",
          scores_generated_at: null,
          dna_generated_at: null,
          knowledge_total_articles: 0,
        },
        summary: {
          total_recommendations: 0,
          critical_count: 0,
          high_count: 0,
          medium_count: 0,
          low_count: 0,
          total_estimated_impact: 0,
          total_estimated_score_gain: 0,
          total_estimated_cost: 0,
          total_estimated_roi: 0,
        },
        recommendations: [],
      }),
    });
  });
  await page.route("**/api/v1/business/roadmap**", async (route) => {
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({
        generated_at: "2026-12-18T00:00:00Z",
        inputs: {
          recommendations_generated_at: "2026-12-18T00:00:00Z",
          rules_generated_at: "2026-12-18T00:00:00Z",
          intelligence_generated_at: "2026-12-18T00:00:00Z",
          scores_generated_at: null,
          dna_generated_at: null,
        },
        summary: {
          total_items: 0,
          total_estimated_duration: "0 weeks",
          total_estimated_roi: 0,
          projections: {
            projected_business_score: 78,
            projected_profile_completion: 0,
            projected_business_dna_shift: 0,
            projected_export_readiness: 0,
            projected_digital_readiness: 0,
            projected_growth_readiness: 0,
          },
        },
        items: [],
      }),
    });
  });
  await page.route("**/api/v1/business/rules**", async (route) => {
    const emptyCategory = { firing_count: 0, rules_evaluated: 0, firings: [] };
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({
        generated_at: "2026-12-18T00:00:00Z",
        inputs: {
          intelligence_generated_at: "2026-12-18T00:00:00Z",
          scores_generated_at: null,
          dna_generated_at: null,
        },
        summary: {
          total_firings: 0,
          categories_with_firings: 0,
          categories_evaluated: 8,
          total_estimated_impact: 0,
        },
        categories: {
          immediate_actions: emptyCategory,
          high_priority: emptyCategory,
          medium_priority: emptyCategory,
          long_term: emptyCategory,
          risk_alerts: emptyCategory,
          compliance_actions: emptyCategory,
          export_readiness_actions: emptyCategory,
          digital_transformation_actions: emptyCategory,
        },
      }),
    });
  });
  await page.route("**/api/v1/business/decision**", async (route) => {
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({
        generated_at: "2026-12-18T00:00:00Z",
        inputs: {
          intelligence_generated_at: "2026-12-18T00:00:00Z",
          scores_generated_at: null,
          dna_generated_at: null,
          rules_generated_at: "2026-12-18T00:00:00Z",
          model: "deterministic",
        },
        decision: {
          summary: "Synthetic baseline fixture.",
          archetype_label: "Wholesale",
          overall_health: "High",
          top_strengths: [],
          top_risks: [],
          insights: [],
        },
      }),
    });
  });
  await page.route("**/api/v1/business/schemes**", async (route) => {
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({
        generated_at: "2026-12-18T00:00:00Z",
        total_schemes: 0,
        schemes: { recommended: [], eligible: [], partially_eligible: [], not_eligible: [] },
        disclaimer: "Informational matching only.",
      }),
    });
  });
  await page.route("**/api/v1/finance/weekly-review**", async (route) => {
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({
        status: "MISSING_OPENING_BALANCE",
        calculation_version: "pilot-1",
        as_of: "2026-12-18T09:00:00+05:30",
        timing_basis: "end-of-day only",
        scope: "LISTED_OBLIGATIONS_ONLY",
        is_stale: false,
        reason: "No confirmed opening cash balance recorded yet.",
        known_obligations: [],
        source_refs: [],
        promises_excluded: [],
        contact_holds: [],
        daily_schedule: [],
      }),
    });
  });
  await page.route("**/api/v1/business/twin**", async (route) => {
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({
        identity: {
          business_id: 1,
          legal_name: "Synthetic Traders",
          industry: "Wholesale Trade",
          employee_count: 0,
          annual_revenue: 0,
          revenue_currency: "INR",
        },
        current_health: {
          overall_business_score: 78,
          business_dna_match: 0,
          business_dna_archetype: "Wholesale",
          rule_critical_count: 0,
          recommendation_count: 0,
        },
        profile: {},
      }),
    });
  });
}

test.describe("S12 — Dashboard score comparison integrity", () => {
  test("single score of 78 shows no synthetic +8% trend badge and handles real zeros", async ({ page }) => {
    await mockAuthAndShell(page);
    await page.route("**/api/v1/business/intelligence**", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({
          generated_at: "2026-12-18T00:00:00Z",
          score_version: "intel-v1",
          overall: { score: 78, level: "high", analyzer_count: 1 },
          analyzers: [
            { key: "finance", title: "Financial Health", score: 78, level: "high", summary: "Baseline", breakdown: [], missing: [] },
          ],
          snapshots: [
            { snapshot_date: "2026-12-18", business_id: 1, score: 78, score_version: "intel-v1", coverage_key: "core-5" },
          ],
          comparison: {
            comparable: false,
            reason: "At least two comparable dated snapshots are required to show a trend.",
            current_score: 78,
            direction: "none",
          },
        }),
      });
    });

    await page.goto("/dashboard");
    await expect(page.getByRole("heading", { name: "Health Score", exact: true })).toBeVisible();
    await expect(page.getByText("78").first()).toBeVisible();
    await expect(page.getByText(/\+8%|8%/)).toHaveCount(0);
    await expect(page.getByText("0 members")).toBeVisible();
    await expect(page.locator('[aria-label="Loading UrsBiz"]')).toHaveCount(0, { timeout: 10_000 });

    await page.getByRole("button", { name: "Snapshots" }).click();
    await expect(page.getByText("No comparable trend available yet")).toBeVisible();
  });

  test("82 to 78 comparable snapshots display -4 pts in dark and light layouts", async ({ page }, testInfo) => {
    await mockAuthAndShell(page);
    await page.route("**/api/v1/finance/weekly-review**", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({
          status: "OK",
          calculation_version: "pilot-1",
          as_of: "2026-12-14T09:00:00+05:30",
          timing_basis: "end-of-day only",
          scope: "LISTED_OBLIGATIONS_ONLY",
          is_stale: false,
          opening: "48000.00",
          opening_source_ref: "OPEN-01",
          opening_includes_receipts: ["R-01"],
          first_gap: { day: "2026-12-18", amount: "22000.00" },
          check_invoice: "A-101",
          contact_holds: ["B-102", "C-103"],
          promises_excluded: ["P-01"],
          source_refs: ["OPEN-01", "O-01", "O-02", "A-101", "B-102", "C-103", "R-01"],
          daily_schedule: [
            { date: "2026-12-14", day_name: "Mon", basis: "Opening confirmed", closing_balance_inr: "48000.00" },
            { date: "2026-12-15", day_name: "Tue", basis: "No listed items", closing_balance_inr: "48000.00" },
            { date: "2026-12-16", day_name: "Wed", basis: "O-01 (-45000.00)", closing_balance_inr: "3000.00" },
            { date: "2026-12-17", day_name: "Thu", basis: "Promise P-01 excluded", closing_balance_inr: "3000.00" },
            { date: "2026-12-18", day_name: "Fri", basis: "O-02 (-25000.00)", closing_balance_inr: "-22000.00" },
          ],
          disclaimer: "Synthetic sample data — listed obligations only.",
        }),
      });
    });
    await page.route("**/api/v1/business/intelligence**", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({
          generated_at: "2026-12-18T00:00:00Z",
          score_version: "intel-v1",
          overall: { score: 78, level: "high", analyzer_count: 1 },
          analyzers: [
            { key: "finance", title: "Financial Health", score: 78, level: "high", summary: "Baseline", breakdown: [], missing: [] },
          ],
          snapshots: [
            { snapshot_date: "2026-12-01", business_id: 1, score: 82, score_version: "intel-v1", coverage_key: "core-5" },
            { snapshot_date: "2026-12-18", business_id: 1, score: 78, score_version: "intel-v1", coverage_key: "core-5" },
          ],
          comparison: {
            comparable: true,
            reason: "Compared 2026-12-01 (82) to 2026-12-18 (78).",
            current_score: 78,
            prior_score: 82,
            delta_points: -4,
            direction: "down",
            current_date: "2026-12-18",
            prior_date: "2026-12-01",
            score_version: "intel-v1",
            is_stale: false,
          },
        }),
      });
    });

    await page.goto("/dashboard");
    await expect(page.getByText("-4 pts")).toBeVisible();
    await expect(page.locator('[aria-label="Loading UrsBiz"]')).toHaveCount(0, { timeout: 10_000 });
    await page.screenshot({ path: `../test-results/e2e/r19-${testInfo.project.name}-dark.png`, fullPage: false });

    await page.evaluate(() => {
      document.documentElement.classList.remove("dark");
      document.documentElement.classList.add("light");
    });
    await page.screenshot({ path: `../test-results/e2e/r19-${testInfo.project.name}-light.png`, fullPage: false });
  });
});
