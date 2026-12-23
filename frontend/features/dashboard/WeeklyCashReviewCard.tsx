"use client";

import React, { useEffect, useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import Link from "next/link";
import {
  AlertTriangle,
  Calendar,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  Layers,
  ShieldAlert,
  Wallet,
} from "lucide-react";
import { DashboardCard } from "@/components/dashboard/DashboardCard";
import { Button } from "@/components/ui/button";
import { useAuth } from "@/hooks/use-auth";
import { useLanguage } from "@/context/language-context";
import { queryKeys } from "@/lib/query-keys";
import { weeklyCashService } from "@/services/weekly-cash-service";
import { DailyCashBrief } from "./DailyCashBrief";
import { ExampleCashWeek } from "./ExampleCashWeek";
import { WeeklyCashWorkspace, type WorkspaceTab } from "./WeeklyCashWorkspace";

export const WEEKLY_CASH_CARD_ENABLED =
  process.env.NEXT_PUBLIC_ENABLE_WEEKLY_CASH_CARD !== "false";

function formatShortInr(raw: string): string {
  const s = raw.trim();
  if (/^-?\d+\.\d{2}$/.test(s)) {
    const [whole, fraction] = s.replace(/^-/, "").split(".");
    return `${s.startsWith("-") ? "−" : ""}₹${BigInt(whole).toLocaleString("en-IN")}.${fraction}`;
  }
  const num = Number(s);
  if (Number.isNaN(num)) return raw;
  return `${num < 0 ? "−" : ""}₹${Math.abs(num).toLocaleString("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
}

/**
 * Optional feature-flagged Weekly Cash Review card (R27) with expandable
 * workspace (R22-R30). Clears and cancels every weekly-cash query on business switch.
 */
export function WeeklyCashReviewCard() {
  const { user } = useAuth();
  const kn = useLanguage().language === "kn";
  const t = (en: string, ka: string) => (kn ? ka : en);
  const activeBusinessId = user?.active_business_id ?? null;
  const queryClient = useQueryClient();
  const [showEvidence, setShowEvidence] = useState(false);
  const [showWorkspace, setShowWorkspace] = useState(false);
  const [tabRequest, setTabRequest] = useState<{ tab: WorkspaceTab; seq: number } | undefined>(undefined);

  const query = useQuery({
    queryKey: queryKeys.weeklyCashReview(activeBusinessId),
    queryFn: () => weeklyCashService.getWeeklyReview(undefined, 7, activeBusinessId),
    enabled: WEEKLY_CASH_CARD_ENABLED && Boolean(user),
    staleTime: 1000 * 30,
    retry: 1,
  });

  useEffect(() => {
    setShowEvidence(false);
    setShowWorkspace(false);
    setTabRequest(undefined);
  }, [activeBusinessId]);

  useEffect(() => {
    const onSwitch = () => {
      setShowEvidence(false);
      setShowWorkspace(false);
      setTabRequest(undefined);
      void queryClient.cancelQueries({
        predicate: (q) =>
          typeof q.queryKey[0] === "string" && q.queryKey[0].startsWith("weekly-cash-"),
      });
      queryClient.removeQueries({
        predicate: (q) =>
          typeof q.queryKey[0] === "string" && q.queryKey[0].startsWith("weekly-cash-"),
      });
    };
    window.addEventListener("ursbiz:business-changed", onSwitch);
    return () => window.removeEventListener("ursbiz:business-changed", onSwitch);
  }, [queryClient]);

  if (!WEEKLY_CASH_CARD_ENABLED) return null;

  const isStaleBusinessPayload =
    query.data?.business_id != null &&
    activeBusinessId != null &&
    Number(query.data.business_id) !== Number(activeBusinessId);

  if (query.isLoading || isStaleBusinessPayload) {
    return (
      <DashboardCard
        badge={t("Cash Review (Pilot)", "ನಗದು ಪರಿಶೀಲನೆ (ಪೈಲಟ್)")}
        title={t("Weekly Cash Review", "ವಾರದ ನಗದು ಪರಿಶೀಲನೆ")}
        caption={t(
          "Loading confirmed opening balance and listed obligations...",
          "ದೃಢಪಡಿಸಿದ ಆರಂಭಿಕ ನಗದು ಮತ್ತು ಪಾವತಿಗಳನ್ನು ಲೋಡ್ ಮಾಡಲಾಗುತ್ತಿದೆ...",
        )}
      >
        <div className="h-16 animate-pulse rounded-lg bg-secondary/60" />
      </DashboardCard>
    );
  }

  if (query.isError) {
    return (
      <DashboardCard
        badge={t("Cash Review (Pilot)", "ನಗದು ಪರಿಶೀಲನೆ (ಪೈಲಟ್)")}
        title={t("Weekly Cash Review", "ವಾರದ ನಗದು ಪರಿಶೀಲನೆ")}
        caption={t("Could not load weekly cash review.", "ವಾರದ ನಗದು ಪರಿಶೀಲನೆ ಲೋಡ್ ಆಗಲಿಲ್ಲ.")}
      >
        <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-rose-500">
          <span>{query.error instanceof Error ? query.error.message : t("Service unavailable", "ಸೇವೆ ಲಭ್ಯವಿಲ್ಲ")}</span>
          <Button size="sm" variant="outline" onClick={() => void query.refetch()}>
            {t("Retry", "ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ")}
          </Button>
        </div>
      </DashboardCard>
    );
  }

  const data = query.data;
  if (!data) return null;

  const openWorkspaceTab = (target: WorkspaceTab) => {
    setShowWorkspace(true);
    setTabRequest((prev) => ({ tab: target, seq: (prev?.seq ?? 0) + 1 }));
  };

  const basisLabel = (basis: string) => {
    if (basis === "ACTUAL_OPENING") return t("Opening balance", "ಆರಂಭಿಕ ನಗದು");
    if (basis === "PROJECTED") return t("Projected", "ಅಂದಾಜು");
    return basis;
  };

  return (
    <DashboardCard
      badge={
        data.is_stale
          ? t("Cash Review • Stale Opening", "ನಗದು ಪರಿಶೀಲನೆ • ಹಳೆಯ ಆರಂಭಿಕ")
          : t("Cash Review • Listed Obligations Only", "ನಗದು ಪರಿಶೀಲನೆ • ಪಟ್ಟಿಯ ಪಾವತಿಗಳು ಮಾತ್ರ")
      }
      title={t("Weekly Cash Review", "ವಾರದ ನಗದು ಪರಿಶೀಲನೆ")}
      caption={`${t("Opening balance at", "ಆರಂಭಿಕ ನಗದು ದಿನಾಂಕ")} ${data.opening_as_of || data.as_of || t("unconfirmed", "ದೃಢಪಟ್ಟಿಲ್ಲ")} • ${t("Latest records", "ಇತ್ತೀಚಿನ ದಾಖಲೆಗಳು")}${data.latest_receipt_date ? " • " + t("Receipts through", "ರಸೀದಿಗಳು") + " " + data.latest_receipt_date : ""} • ${data.timing_basis}`}
      data-testid="weekly-cash-review-card"
    >
      {data.status === "MISSING_OPENING_BALANCE" ? (
        <div className="rounded-lg border border-amber-500/30 bg-amber-500/10 p-4 text-xs text-amber-700 dark:text-amber-300 space-y-2" lang={kn ? "kn" : "en"}>
          <div className="flex items-center gap-2 font-semibold">
            <AlertTriangle className="size-4 shrink-0" />
            <span>{t("Opening cash balance missing", "ಆರಂಭಿಕ ನಗದು ಬಾಕಿ ಇಲ್ಲ")}</span>
          </div>
          <p>{data.reason}</p>
          {data.known_obligations && data.known_obligations.length > 0 && (
            <p className="text-foreground">
              {t("Listed obligations on record", "ದಾಖಲಾದ ಪಾವತಿಗಳು")}: {data.known_obligations.length} (e.g.{" "}
              {data.known_obligations.map((o) => `${o.obligation_ref}: ₹${o.amount_inr}`).join(", ")}).
            </p>
          )}
          <div className="pt-1">
            <Button
              type="button"
              size="sm"
              variant="outline"
              onClick={() => setShowWorkspace((v) => !v)}
            >
              <Layers className="mr-1.5 size-3.5" />
              {showWorkspace
                ? t("Hide Cash Workspace", "ನಗದು ಕಾರ್ಯಸ್ಥಳ ಮುಚ್ಚಿ")
                : t("Open Cash Workspace", "ನಗದು ಕಾರ್ಯಸ್ಥಳ ತೆರೆಯಿರಿ")}
            </Button>
          </div>
        </div>
      ) : (
        <div className="space-y-4" lang={kn ? "kn" : "en"}>
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
            <div className="min-w-0 overflow-hidden rounded-lg border border-border bg-secondary/40 p-3">
              <div className="flex items-start gap-1.5 text-[11px] text-muted-foreground">
                <Wallet className="mt-0.5 size-3.5 shrink-0" />
                <span className="min-w-0 break-words">
                  {t("Confirmed Opening", "ದೃಢಪಡಿಸಿದ ಆರಂಭಿಕ")} ({data.opening_source_ref})
                </span>
              </div>
              <div className="mt-1 break-words text-base font-bold tabular-nums text-foreground sm:text-lg">
                {formatShortInr(data.opening || "0.00")}
              </div>
            </div>

            <div className="min-w-0 overflow-hidden rounded-lg border border-border bg-secondary/40 p-3" data-testid="weekly-first-gap-tile">
              <div className="flex items-start gap-1.5 text-[11px] text-muted-foreground">
                <Calendar className="mt-0.5 size-3.5 shrink-0" />
                <span className="min-w-0 break-words">
                  {t("First Projected Shortfall", "ಮೊದಲ ಅಂದಾಜು ಕೊರತೆ")}
                </span>
              </div>
              <div
                className={`mt-1 break-words text-base font-bold tabular-nums leading-snug sm:text-lg ${
                  data.first_gap ? "text-rose-500" : "text-emerald-600 dark:text-emerald-400"
                }`}
              >
                {data.first_gap
                  ? `${formatShortInr(data.first_gap.amount)} ${t("on", "ದಿನಾಂಕ")} ${data.first_gap.day}`
                  : t("No gap in horizon", "ಈ ಅವಧಿಯಲ್ಲಿ ಕೊರತೆ ಇಲ್ಲ")}
              </div>
            </div>

            <div className="min-w-0 overflow-hidden rounded-lg border border-border bg-secondary/40 p-3">
              <div className="flex items-start gap-1.5 text-[11px] text-muted-foreground">
                {data.contact_holds.length > 0 ? (
                  <ShieldAlert className="mt-0.5 size-3.5 shrink-0 text-amber-500" />
                ) : (
                  <CheckCircle2 className="mt-0.5 size-3.5 shrink-0 text-emerald-500" />
                )}
                <span className="min-w-0 break-words">
                  {t("Invoice To Verify First", "ಮೊದಲು ಪರಿಶೀಲಿಸಬೇಕಾದ ಬಿಲ್")}
                </span>
              </div>
              <div className="mt-1 break-words text-base font-bold text-foreground sm:text-lg">
                {data.check_invoice || t("None queued", "ಯಾವುದೂ ಇಲ್ಲ")}
              </div>
              {data.contact_holds.length > 0 && (
                <p className="mt-0.5 break-words text-[11px] text-amber-600 dark:text-amber-400">
                  {t("Holds (do not contact):", "ತಡೆಹಿಡಿದ ಬಿಲ್‌ಗಳು (ಸಂಪರ್ಕಿಸಬೇಡಿ):")} {data.contact_holds.join(", ")}
                </p>
              )}
            </div>
          </div>

          <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
            <div className="flex flex-wrap items-center gap-3">
              <button
                type="button"
                onClick={() => setShowEvidence((v) => !v)}
                className="inline-flex items-center gap-1 font-medium text-primary hover:underline"
              >
                {showEvidence ? <ChevronUp className="size-3.5" /> : <ChevronDown className="size-3.5" />}
                {showEvidence
                  ? t("Hide evidence & daily schedule", "ಆಧಾರ ಮತ್ತು ದಿನದ ಪಟ್ಟಿ ಮುಚ್ಚಿ")
                  : t("Inspect evidence & daily schedule", "ಆಧಾರ ಮತ್ತು ದಿನದ ಪಟ್ಟಿ ನೋಡಿ")}
              </button>
              <button
                type="button"
                onClick={() => setShowWorkspace((v) => !v)}
                className="inline-flex items-center gap-1 font-medium text-primary hover:underline"
              >
                <Layers className="size-3.5" />
                {showWorkspace
                  ? t("Hide Cash Workspace", "ನಗದು ಕಾರ್ಯಸ್ಥಳ ಮುಚ್ಚಿ")
                  : t("Open Cash Workspace", "ನಗದು ಕಾರ್ಯಸ್ಥಳ ತೆರೆಯಿರಿ")}
              </button>
              {data.first_gap && (
                <button
                  type="button"
                  onClick={() => openWorkspaceTab("simulate")}
                  className="inline-flex items-center gap-1 font-medium text-amber-700 hover:underline dark:text-amber-300"
                >
                  {t("Simulate a payment", "ಪಾವತಿ ಪ್ರಯೋಗಿಸಿ")} →
                </button>
              )}
            </div>
            <Link href="/what-if" className="text-xs font-medium text-muted-foreground hover:text-foreground underline-offset-2 hover:underline">
              {t("Compare receipt timing in What-If →", "What-If ನಲ್ಲಿ ದಿನಾಂಕ ಹೋಲಿಸಿ →")}
            </Link>
          </div>

          {showEvidence && (
            <div className="space-y-3 rounded-lg border border-border bg-background/60 p-3 text-xs">
              <p className="break-words text-muted-foreground">
                <strong>{t("Source Refs:", "ಮೂಲ ದಾಖಲೆಗಳು:")}</strong> {data.source_refs.join(", ") || t("None", "ಯಾವುದೂ ಇಲ್ಲ")} •{" "}
                <strong>{t("Promises Excluded:", "ಹೊರತುಪಡಿಸಿದ ಭರವಸೆಗಳು:")}</strong> {data.promises_excluded.join(", ") || t("None", "ಯಾವುದೂ ಇಲ್ಲ")}
                {data.opening_includes_receipts && data.opening_includes_receipts.length > 0 && (
                  <>
                    {" "}• <strong>{t("Already in Opening Cash:", "ಆರಂಭಿಕ ನಗದಿನಲ್ಲಿ ಸೇರಿದವು:")}</strong> {data.opening_includes_receipts.join(", ")}
                  </>
                )}
              </p>
              <div className="overflow-x-auto">
                <table className="w-full text-left text-[11px] sm:text-xs">
                  <thead className="border-b border-border text-muted-foreground">
                    <tr>
                      <th className="py-1.5 pr-2 whitespace-nowrap">{t("Date", "ದಿನಾಂಕ")}</th>
                      <th className="hidden py-1.5 pr-3 sm:table-cell">{t("Day", "ವಾರ")}</th>
                      <th className="py-1.5 pr-2">{t("Details", "ವಿವರ")}</th>
                      <th className="py-1.5 text-right whitespace-nowrap">{t("Closing", "ಅಂತಿಮ")}</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-border/50 font-mono">
                    {data.daily_schedule.map((d) => {
                      const val = Number(d.closing_balance_inr);
                      const formatted = formatShortInr(d.closing_balance_inr);
                      const items = (d.movements ?? []).filter((m) => Number(m.amount_inr) !== 0);
                      return (
                      <tr key={d.date}>
                        <td className="py-1.5 pr-2 align-top whitespace-nowrap">
                          <div>{d.date.slice(5)}</div>
                          <div className="font-sans text-[10px] text-muted-foreground sm:hidden">{d.day_name.slice(0, 3)}</div>
                        </td>
                        <td className="hidden py-1.5 pr-3 align-top font-sans whitespace-nowrap sm:table-cell">{d.day_name}</td>
                        <td className="min-w-0 py-1.5 pr-2 align-top font-sans text-muted-foreground">
                          <div>{basisLabel(d.basis)}</div>
                          {items.length > 0 && (
                            <ul className="mt-0.5 space-y-0.5 text-[10px] sm:text-[11px]">
                              {items.map((m, idx) => (
                                <li key={`${d.date}-${m.ref}-${idx}`} className="break-words tabular-nums">
                                  <span className="font-mono font-medium text-foreground">{m.ref}</span>{" "}
                                  {formatShortInr(m.amount_inr)}
                                </li>
                              ))}
                            </ul>
                          )}
                        </td>
                        <td
                          className={`py-1.5 align-top text-right whitespace-nowrap ${
                            val < 0 ? "text-rose-500 font-semibold" : "text-foreground"
                          }`}
                        >
                          {formatted}
                        </td>
                      </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
              {data.disclaimer && <p className="text-[11px] text-muted-foreground">{data.disclaimer}</p>}
            </div>
          )}
        </div>
      )}

      {activeBusinessId != null && <DailyCashBrief key={activeBusinessId} businessId={activeBusinessId} />}
      <ExampleCashWeek />
      {showWorkspace && (
        <WeeklyCashWorkspace key={activeBusinessId} tabRequest={tabRequest} onUpdated={() => void query.refetch()} />
      )}
    </DashboardCard>
  );
}
