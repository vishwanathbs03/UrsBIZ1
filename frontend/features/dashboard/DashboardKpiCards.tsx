"use client";

import React from "react";
import { Activity, AlertTriangle, IndianRupee, Users } from "lucide-react";
import { MetricCard } from "@/components/common/MetricCard";
import type { TwinResponse } from "@/types/analytics";
import type { IntelligenceResponse } from "@/types/dashboard";

interface DashboardKpiCardsProps {
  twin?: TwinResponse | null;
  intelligence?: IntelligenceResponse | null;
}

function formatRevenue(
  val: number | undefined | null,
): { formatted: string; suffix: string; isZero: boolean } {
  if (val == null || val < 0) {
    return { formatted: "—", suffix: "", isZero: false };
  }
  if (val === 0) {
    return { formatted: "0", suffix: "", isZero: true };
  }
  // Indian currency format: 1,00,00,000 = 1 Crore; 1,00,000 = 1 Lakh
  if (val >= 10000000) {
    return { formatted: (val / 10000000).toFixed(2), suffix: "Cr", isZero: false };
  }
  if (val >= 100000) {
    return { formatted: (val / 100000).toFixed(1), suffix: "Lakh", isZero: false };
  }
  return { formatted: val.toLocaleString("en-IN"), suffix: "", isZero: false };
}

/**
 * Key Performance Indicator Cards (R19 Trust & Genuine Comparisons).
 *
 * - Never derives synthetic trend percentages from a single score.
 * - Preserves real zeros (0 revenue, 0 employees, 0 alerts).
 * - Separates profile-declared revenue from audited ledger actuals.
 * - Shows missing/unavailable risk states honestly instead of "Optimal safety".
 */
export function DashboardKpiCards({ twin, intelligence }: DashboardKpiCardsProps) {
  const revenueNum = twin?.identity?.annual_revenue;
  const { formatted: revValue, suffix: revSuffix } = formatRevenue(revenueNum);
  const hasRevenue = revValue !== "—";

  const healthScore = intelligence?.overall?.score ?? null;
  const comparison = intelligence?.comparison ?? null;
  const hasComparableTrend = Boolean(
    comparison && comparison.comparable && comparison.delta_points != null,
  );
  const trendDirection: "up" | "down" | "neutral" | undefined = hasComparableTrend
    ? comparison!.direction === "up"
      ? "up"
      : comparison!.direction === "down"
      ? "down"
      : "neutral"
    : undefined;

  const employeeCount = twin?.identity?.employee_count;
  const hasEmployees = employeeCount != null && employeeCount >= 0;

  const analyzers = intelligence?.analyzers ?? [];
  const hasRiskData = healthScore != null && analyzers.length > 0;
  const riskAnalyzers = analyzers.filter((a) => a.level === "low" || a.score < 60);
  const riskCount = riskAnalyzers.length;

  return (
    <section
      aria-label="Key Performance Indicators"
      className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4"
    >
      {/* 1. Declared Annual Revenue (Profile — never labeled audited actual) */}
      <MetricCard
        badge="Profile Declared"
        title="Annual Revenue"
        value={hasRevenue ? revValue : "Not set"}
        prefix={hasRevenue ? "₹" : ""}
        suffix={revSuffix}
        caption={
          hasRevenue ? "Self-declared profile annual turnover" : "Update profile to add revenue"
        }
        icon={<IndianRupee className="size-4" aria-hidden="true" />}
        accentColor="blue"
        trendDirection={hasRevenue ? "neutral" : undefined}
        trendLabel={hasRevenue ? "Declared baseline" : "Pending setup"}
        provenance="rule-engine"
      />

      {/* 2. Business Health Score — genuine snapshot comparison only */}
      <MetricCard
        badge="Readiness Index"
        title="Health Score"
        value={healthScore != null ? healthScore : "—"}
        suffix={healthScore != null ? "/100" : ""}
        caption={
          healthScore == null
            ? "Complete profile for evaluation"
            : hasComparableTrend
            ? `vs ${comparison!.prior_date} (${comparison!.prior_score}/100)`
            : comparison?.reason || "No prior comparable snapshot"
        }
        icon={<Activity className="size-4" aria-hidden="true" />}
        accentColor="cyan"
        trendDelta={hasComparableTrend ? comparison!.delta_points! : undefined}
        trendUnit=" pts"
        trendDirection={trendDirection}
        trendLabel={
          hasComparableTrend
            ? `Since ${comparison!.prior_date}`
            : comparison?.is_stale
            ? "Snapshot stale"
            : undefined
        }
        provenance="rule-engine"
      />

      {/* 3. Workforce Scale (preserves explicit 0) */}
      <MetricCard
        badge="Operations"
        title="Active Workforce"
        value={hasEmployees ? employeeCount : "—"}
        suffix={hasEmployees ? (employeeCount === 1 ? " member" : " members") : ""}
        caption={
          twin?.profile?.capacity_utilization_pct != null
            ? `${twin.profile.capacity_utilization_pct}% capacity utilization`
            : "Declared workforce on record"
        }
        icon={<Users className="size-4" aria-hidden="true" />}
        accentColor="emerald"
        trendDirection={hasEmployees ? "neutral" : undefined}
        trendLabel={twin?.identity?.sub_industry || "Profile record"}
        provenance="rule-engine"
      />

      {/* 4. Risk Watchlist — never claim Optimal safety when risk data is missing */}
      <MetricCard
        badge="Risk Audit"
        title="Risk Vectors"
        value={hasRiskData ? riskCount : "—"}
        suffix={hasRiskData ? (riskCount === 1 ? " alert" : " alerts") : ""}
        caption={
          !hasRiskData
            ? "Risk data unavailable"
            : riskCount > 0
            ? `${riskAnalyzers[0]?.title || "Operations"} requires attention`
            : "0 low-scoring lenses in current audit"
        }
        icon={<AlertTriangle className="size-4" aria-hidden="true" />}
        accentColor={!hasRiskData ? "blue" : riskCount > 0 ? "amber" : "emerald"}
        trendDirection={!hasRiskData ? undefined : riskCount > 0 ? "down" : "neutral"}
        trendLabel={
          !hasRiskData
            ? undefined
            : riskCount > 0
            ? "Requires review"
            : "0 alerts"
        }
        provenance="rule-engine"
      />
    </section>
  );
}
