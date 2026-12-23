"use client";

import React, { useMemo, useState } from "react";
import { BarChart3, LineChart as LineIcon, ShieldCheck } from "lucide-react";
import { ChartCard } from "@/components/common/ChartCard";
import { RadarChart } from "@/components/dashboard/RadarChart";
import { LineChart } from "@/components/dashboard/LineChart";
import { LevelBadge } from "./LevelBadge";
import { levelToTone } from "./tones";
import { Button } from "@/components/ui/button";
import type { IntelligenceResponse } from "@/types/dashboard";

interface DashboardPerformanceChartProps {
  intelligence?: IntelligenceResponse | null;
}

/**
 * Operational Performance & Dated Snapshot Comparison (R19).
 *
 * - Never fabricates quarterly history or unsourced industry benchmark lines.
 * - Plots trend line strictly from >= 2 comparable dated snapshots sharing the
 *   same business_id, score_version, and coverage_key.
 */
export function DashboardPerformanceChart({ intelligence }: DashboardPerformanceChartProps) {
  const [viewMode, setViewMode] = useState<"radar" | "trend">("radar");
  const analyzers = intelligence?.analyzers || [];

  const radarData = analyzers.map((a) => ({
    axis: a.title.replace(" Health", "").replace(" Management", ""),
    value: a.score,
  }));

  const comparableSeries = useMemo(() => {
    const raw = intelligence?.snapshots || [];
    if (raw.length < 2) return null;
    const latest = [...raw].sort((a, b) => a.snapshot_date.localeCompare(b.snapshot_date)).at(-1);
    if (!latest) return null;

    const matching = raw
      .filter(
        (s) =>
          s.business_id === latest.business_id &&
          s.score_version === latest.score_version &&
          s.coverage_key === latest.coverage_key,
      )
      .sort((a, b) => a.snapshot_date.localeCompare(b.snapshot_date));

    if (matching.length < 2) return null;
    return {
      labels: matching.map((s) => s.snapshot_date),
      series: [
        {
          label: `Observed Score (${latest.score_version})`,
          values: matching.map((s) => s.score),
          color: "#3B82F6",
        },
      ],
      version: latest.score_version,
      coverage: latest.coverage_key,
    };
  }, [intelligence?.snapshots]);

  return (
    <section
      aria-label="Business Performance & Maturity Insights"
      className="grid grid-cols-1 gap-6 lg:grid-cols-3"
    >
      {/* Operational Radar / Dated Snapshot Trend (2 cols) */}
      <div className="lg:col-span-2">
        <ChartCard
          badge="Readiness Spectrum"
          title="Operational Maturity Lenses"
          description="Deterministic profile-readiness index evaluated from entered business data."
          action={
            <div className="flex items-center gap-1 rounded-lg border border-border/80 bg-secondary/60 p-1">
              <Button
                size="sm"
                variant={viewMode === "radar" ? "secondary" : "ghost"}
                onClick={() => setViewMode("radar")}
                className="h-7 gap-1.5 px-2.5 text-xs"
              >
                <BarChart3 className="size-3.5" aria-hidden="true" />
                <span>Radar</span>
              </Button>
              <Button
                size="sm"
                variant={viewMode === "trend" ? "secondary" : "ghost"}
                onClick={() => setViewMode("trend")}
                className="h-7 gap-1.5 px-2.5 text-xs"
              >
                <LineIcon className="size-3.5" aria-hidden="true" />
                <span>Snapshots</span>
              </Button>
            </div>
          }
          footer={
            <div className="flex flex-wrap items-center justify-between gap-2">
              <span className="inline-flex items-center gap-1 text-[11px] font-medium text-emerald-400">
                <ShieldCheck className="size-3.5" aria-hidden="true" /> Deterministic Rule Engine
              </span>
              <span className="text-[11px] text-muted-foreground">
                {comparableSeries
                  ? `Comparable snapshots (${comparableSeries.version} • ${comparableSeries.coverage})`
                  : "Actual snapshots only — scenario targets live in What-If Simulator"}
              </span>
            </div>
          }
        >
          {analyzers.length === 0 ? (
            <div className="flex flex-col items-center justify-center p-8 text-center text-muted-foreground">
              <p className="text-sm">
                Complete your profile to generate your operational radar profile.
              </p>
            </div>
          ) : viewMode === "radar" ? (
            <div className="w-full max-w-md py-2">
              <RadarChart data={radarData} ariaLabel="Operational performance radar" />
            </div>
          ) : comparableSeries ? (
            <div className="w-full py-2">
              <LineChart
                labels={comparableSeries.labels}
                series={comparableSeries.series}
                max={100}
                ariaLabel="Comparable dated health score snapshots"
              />
            </div>
          ) : (
            <div className="flex flex-col items-center justify-center p-8 text-center text-muted-foreground space-y-2">
              <p className="text-sm font-medium text-foreground">No comparable trend available yet</p>
              <p className="max-w-md text-xs">
                {intelligence?.comparison?.reason ||
                  "At least two dated snapshots with matching score version and data coverage are required before drawing a trajectory. No historical quarters or benchmarks are estimated."}
              </p>
            </div>
          )}
        </ChartCard>
      </div>

      {/* Operational Lenses Breakdown List (1 col) */}
      <div className="shadow-soft flex flex-col rounded-xl border border-border/80 bg-card/90 p-5 backdrop-blur-md">
        <div className="flex items-center justify-between border-b border-border/60 pb-3">
          <h3 className="text-sm font-bold uppercase tracking-wider text-muted-foreground">
            Operational Dimension Audit
          </h3>
          <span className="text-xs font-semibold text-accent">{analyzers.length} Lenses</span>
        </div>

        <ul className="mt-3 flex-1 space-y-2 divide-y divide-border/40 overflow-y-auto pr-1">
          {analyzers.slice(0, 6).map((item) => (
            <li key={item.key} className="flex items-center justify-between pt-2">
              <div className="flex min-w-0 flex-col pr-2">
                <span className="truncate text-xs font-semibold text-foreground">{item.title}</span>
                <span className="truncate text-[10px] text-muted-foreground">
                  {item.summary || `${item.score}/100 score`}
                </span>
              </div>
              <div className="flex shrink-0 items-center gap-2">
                <span className="text-xs font-bold tabular-nums text-foreground">{item.score}</span>
                <LevelBadge level={item.level} tone={levelToTone(item.level)} />
              </div>
            </li>
          ))}
          {analyzers.length === 0 && (
            <li className="py-6 text-center text-xs text-muted-foreground">
              No dimension data recorded yet.
            </li>
          )}
        </ul>
      </div>
    </section>
  );
}
