"use client";

import React, { useEffect, useRef, useState } from "react";
import { Calendar, GitCompare, AlertTriangle } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { weeklyCashService, type CashCompareResponse } from "@/services/weekly-cash-service";

interface TimingAlternative {
  key: string;
  label: string;
  receipt_on?: string;
  amount_inr: string;
  invoice_ref?: string;
  fridayClose: string;
  saturdayClose: string;
  firstGap: string;
  invoiceAfter: string | null;
}

/**
 * R26 — Weekly Cash Receipt Timing Comparison (non-mutating).
 *
 * Calls POST /api/v1/finance/weekly-review/compare for the 4 alternatives
 * against the active business's confirmed opening balance and obligations:
 *   1. No new receipt
 *   2. Full receipt on Thursday
 *   3. Partial ₹10,000 receipt on Thursday
 *   4. Late full receipt on Saturday
 */
export function WeeklyCashTimingPanel() {
  const [invoiceRef, setInvoiceRef] = useState("");
  const [fullAmount, setFullAmount] = useState("");
  const [partialAmount, setPartialAmount] = useState("");
  const [thursdayDate, setThursdayDate] = useState("");
  const [saturdayDate, setSaturdayDate] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [rows, setRows] = useState<TimingAlternative[]>([]);
  const scopeEpochRef = useRef(0);

  useEffect(() => {
    const onSwitch = () => {
      scopeEpochRef.current += 1;
      setRows([]);
      setError(null);
      setLoading(false);
      setInvoiceRef(""); setFullAmount(""); setPartialAmount("");
      setThursdayDate(""); setSaturdayDate("");
    };
    window.addEventListener("ursbiz:business-changed", onSwitch);
    return () => window.removeEventListener("ursbiz:business-changed", onSwitch);
  }, []);

  const fmt = (v: string | null | undefined) => {
    if (v === null || v === undefined) return "—";
    const n = Number(v);
    if (Number.isNaN(n)) return v;
    return `${n < 0 ? "-" : ""}₹${Math.abs(n).toLocaleString("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
  };

  const runComparison = async () => {
    const reqEpoch = scopeEpochRef.current;
    setLoading(true);
    setError(null);
    setRows([]);
    try {
      if (!invoiceRef.trim() || !thursdayDate || !saturdayDate || thursdayDate >= saturdayDate ||
          ![fullAmount, partialAmount].every(v => /^\d{1,12}(\.\d{1,2})?$/.test(v) && Number(v) > 0) ||
          Number(partialAmount) >= Number(fullAmount)) {
        throw new Error("Use an invoice, two increasing dates within the forecast and a partial amount below the full amount.");
      }
      const specs = [
        { key: "none", label: "No new receipt", amount_inr: "0.00" },
        { key: "full", label: `Full on ${thursdayDate}`, invoice_ref: invoiceRef.trim(), receipt_on: thursdayDate, amount_inr: fullAmount },
        { key: "partial", label: `Partial ${fmt(partialAmount)} on ${thursdayDate}`, invoice_ref: invoiceRef.trim(), receipt_on: thursdayDate, amount_inr: partialAmount },
        { key: "late", label: `Late full on ${saturdayDate}`, invoice_ref: invoiceRef.trim(), receipt_on: saturdayDate, amount_inr: fullAmount },
      ];
      const results: TimingAlternative[] = [];
      for (const sp of specs) {
        const res: CashCompareResponse = await weeklyCashService.compareScenario({
          horizon_days: 7,
          invoice_ref: sp.invoice_ref,
          receipt_on: sp.receipt_on,
          amount_inr: sp.amount_inr,
        });
        if (reqEpoch !== scopeEpochRef.current) return;
        if (res.scenario.status === "MISSING_OPENING_BALANCE") {
          setError(res.scenario.reason || "Opening cash balance is missing. Import opening cash on the Dashboard Cash Workspace first.");
          setRows([]);
          return;
        }
        const days = res.scenario.daily_schedule;
        if (sp.receipt_on && !days.some(d => d.date === sp.receipt_on)) {
          throw new Error(`Choose dates within ${days[0]?.date} to ${days.at(-1)?.date}.`);
        }
        if (sp.invoice_ref && res.scenario.hypothetical_invoice_balance_after == null) {
          throw new Error("Invoice not found in this business. Check its reference.");
        }
        const closeOn = (day: number) => days.find(d => new Date(d.date + "T00:00:00Z").getUTCDay() === day)?.closing_balance_inr ?? "—";
        results.push({
          key: sp.key,
          label: sp.label,
          receipt_on: sp.receipt_on,
          amount_inr: sp.amount_inr,
          invoice_ref: sp.invoice_ref,
          fridayClose: closeOn(5),
          saturdayClose: closeOn(6),
          firstGap: res.scenario.first_gap ? `${fmt(res.scenario.first_gap.amount)} on ${res.scenario.first_gap.day}` : "No gap",
          invoiceAfter: res.scenario.hypothetical_invoice_balance_after ?? null,
        });
      }
      if (reqEpoch !== scopeEpochRef.current) return;
      setRows(results);
    } catch (err) {
      if (reqEpoch !== scopeEpochRef.current) return;
      setError(err instanceof Error ? err.message : "Failed to compare receipt timing scenarios.");
    } finally {
      if (reqEpoch === scopeEpochRef.current) {
        setLoading(false);
      }
    }
  };

  return (
    <div
      className="mt-8 rounded-xl border border-border bg-card p-5 space-y-4"
      data-testid="weekly-cash-timing-panel"
    >
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <div className="flex items-center gap-2">
            <GitCompare className="size-4 text-primary" />
            <h3 className="text-sm font-bold text-foreground">Weekly Cash Receipt Timing Comparison (Hypothetical)</h3>
            <Badge variant="secondary" className="text-[10px]">No Ledger Writes</Badge>
          </div>
          <p className="text-xs text-muted-foreground mt-0.5">
            Compare four receipt timing alternatives against your confirmed opening balance and listed obligations.
          </p>
        </div>
        <Button type="button" size="sm" disabled={loading} onClick={() => void runComparison()}>
          <Calendar className="mr-1.5 size-3.5" />
          {loading ? "Comparing..." : "Compare 4 Timing Cases"}
        </Button>
      </div>

      <fieldset disabled={loading} onChange={() => { setRows([]); setError(null); }} className="grid grid-cols-2 gap-3 sm:grid-cols-5 text-xs">
        <label className="space-y-1">
          <span className="text-[11px] text-muted-foreground">Invoice Ref</span>
          <Input value={invoiceRef} onChange={(e) => setInvoiceRef(e.target.value)} className="h-8 text-xs" />
        </label>
        <label className="space-y-1">
          <span className="text-[11px] text-muted-foreground">Full Amount (INR)</span>
          <Input value={fullAmount} onChange={(e) => setFullAmount(e.target.value)} className="h-8 text-xs" />
        </label>
        <label className="space-y-1">
          <span className="text-[11px] text-muted-foreground">Partial Amount (INR)</span>
          <Input value={partialAmount} onChange={(e) => setPartialAmount(e.target.value)} className="h-8 text-xs" />
        </label>
        <label className="space-y-1">
          <span className="text-[11px] text-muted-foreground">On-Time Date</span>
          <Input type="date" value={thursdayDate} onChange={(e) => setThursdayDate(e.target.value)} className="h-8 text-xs" />
        </label>
        <label className="space-y-1">
          <span className="text-[11px] text-muted-foreground">Late Date</span>
          <Input type="date" value={saturdayDate} onChange={(e) => setSaturdayDate(e.target.value)} className="h-8 text-xs" />
        </label>
      </fieldset>

      {error && (
        <div className="flex items-center gap-2 rounded-lg border border-amber-500/40 bg-amber-500/10 p-3 text-xs text-amber-700 dark:text-amber-300">
          <AlertTriangle className="size-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {rows.length > 0 && (
        <div className="overflow-x-auto rounded-lg border border-border">
          <table className="w-full min-w-[560px] text-left text-xs">
            <thead className="bg-secondary/40 text-muted-foreground">
              <tr>
                <th className="whitespace-nowrap p-2.5">Scenario</th>
                <th className="whitespace-nowrap p-2.5 text-right">Friday Close</th>
                <th className="whitespace-nowrap p-2.5 text-right">Saturday Close</th>
                <th className="whitespace-nowrap p-2.5">First Gap</th>
                <th className="whitespace-nowrap p-2.5 text-right">Invoice After</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border/50">
              {rows.map((r) => (
                <tr key={r.key}>
                  <td className="whitespace-nowrap p-2.5 font-medium text-foreground">{r.label}</td>
                  <td className={`whitespace-nowrap p-2.5 text-right font-mono font-semibold ${Number(r.fridayClose) < 0 ? "text-rose-500" : "text-emerald-600 dark:text-emerald-400"}`}>
                    {fmt(r.fridayClose)}
                  </td>
                  <td className={`whitespace-nowrap p-2.5 text-right font-mono ${Number(r.saturdayClose) < 0 ? "text-rose-500" : "text-foreground"}`}>
                    {fmt(r.saturdayClose)}
                  </td>
                  <td className="whitespace-nowrap p-2.5 text-muted-foreground">{r.firstGap}</td>
                  <td className="whitespace-nowrap p-2.5 text-right font-mono text-muted-foreground">{fmt(r.invoiceAfter)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
