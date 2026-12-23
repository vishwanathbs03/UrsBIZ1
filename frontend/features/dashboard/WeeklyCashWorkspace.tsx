"use client";

import React, { useEffect, useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useAuth } from "@/hooks/use-auth";
import { queryKeys } from "@/lib/query-keys";
import {
  AlertTriangle,
  CheckCircle2,
  ClipboardCheck,
  FileSpreadsheet,
  ReceiptIndianRupee,
  RotateCcw,
  ShieldAlert,
  ShieldCheck,
  Upload,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { CashQualityCentre, ImportHelp } from "./CashQualityCentre";
import { CashSimulator } from "./CashSimulator";
import { CorrectionInbox } from "./CorrectionInbox";
import { BusinessActions } from "./BusinessActions";
import { WeeklyInsightsPanel } from "./WeeklyInsightsPanel";
import { ExpensePlanner } from "./ExpensePlanner";
import { useLanguage } from "@/context/language-context";
import { FollowUpCentre } from "./FollowUpCentre";
import { AllocationReversalReview, type ReversalReview } from "./AllocationReversalReview";
import { CashImportGuide } from "./CashImportGuide";
import { CashTrustCentre } from "./CashTrustCentre";
import { CashReviewActions } from "./CashReviewActions";
import { Badge } from "@/components/ui/badge";
import {
  weeklyCashService,
  type CashImportKind,
  type ReceiptGroup,
  type CashImportPreviewResponse,
} from "@/services/weekly-cash-service";

export type WorkspaceTab = "quality" | "simulate" | "actions" | "insights" | "expenses" | "imports" | "invoices" | "followups" | "outcomes" | "trust";

function formatInr(val: string | number | null | undefined): string {
  if (val === null || val === undefined || val === "") return "—";
  // Ledger amounts arrive as decimal strings. Never round a large paise value via Number.
  if (typeof val === "string" && /^-?\d+\.\d{2}$/.test(val)) {
    const [whole, fraction] = val.replace(/^-/, "").split(".");
    return (val.startsWith("-") ? "-₹" : "₹") + BigInt(whole).toLocaleString("en-IN") + "." + fraction;
  }
  const num = Number(val);
  if (Number.isNaN(num)) return String(val);
  return `${num < 0 ? "-" : ""}₹${Math.abs(num).toLocaleString("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
}

function isPositiveInr(val: string | null | undefined): boolean {
  if (!val) return false;
  const s = val.trim();
  if (/^\d+(\.\d{1,2})?$/.test(s)) {
    const [whole, frac = ""] = s.split(".");
    return BigInt(whole) * 100n + BigInt(frac.padEnd(2, "0")) > 0n;
  }
  return Number(s) > 0;
}

function ReceiptBalances({ group, opening = false, kn = false }: { group: ReceiptGroup; opening?: boolean; kn?: boolean }) {
  const title = opening
    ? (kn ? "ಆರಂಭಿಕ ನಗದಿನಲ್ಲಿ ಸೇರಿದವು" : "Already in opening cash")
    : (kn ? "ಹೊಸ ರಸೀದಿಗಳು" : "New receipts");
  return (
    <section aria-label={title} className="min-w-0 rounded-lg border border-border bg-secondary/20 p-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h5 className="font-semibold">{title}</h5>
        <span className="text-xs text-muted-foreground">
          {group.receipt_count} {kn ? "ರಸೀದಿ" : (group.receipt_count === 1 ? "receipt" : "receipts")}
        </span>
      </div>
      <dl className="mt-2 grid grid-cols-1 gap-2 sm:grid-cols-3">
        {[
          [
            opening
              ? (kn ? "ಆರಂಭಿಕದಲ್ಲಿ ಸೇರಿದೆ" : "Included in opening")
              : (kn ? "ಹೊಸ ರಸೀದಿ ನಗದು" : "New receipt cash"),
            group.received_inr,
          ],
          [kn ? "ಬಿಲ್‌ಗಳಿಗೆ ಹಂಚಲಾಗಿದೆ" : "Applied to invoices", group.net_applied_inr],
          [kn ? "ಗ್ರಾಹಕರ ಕ್ರೆಡಿಟ್" : "Customer credit", group.credit_inr],
        ].map(([label, value]) => (
          <div key={label} className="min-w-0">
            <dt className="text-xs text-muted-foreground">{label}</dt>
            <dd className="break-all font-mono text-base font-semibold tabular-nums">{formatInr(value)}</dd>
          </div>
        ))}
      </dl>
      {group.reversed_inr !== "0.00" && (
        <p className="mt-2 break-words border-t border-border pt-2 text-xs text-muted-foreground">
          {kn
            ? `${formatInr(group.applied_inr)} ಒಟ್ಟು ಹಂಚಲಾಗಿದೆ, ${formatInr(group.reversed_inr)} ರದ್ದುಮಾಡಲಾಗಿದೆ. ಹಂಚಿಕೆ ರದ್ದು ಮಾಡಿದರೆ ಹಣ ಮರುಪಾವತಿ ಆಗುವುದಿಲ್ಲ.`
            : `${formatInr(group.applied_inr)} applied in total, ${formatInr(group.reversed_inr)} reversed. Reversing an allocation does not issue a refund.`}
        </p>
      )}
    </section>
  );
}

/**
 * Interactive Weekly Cash Review Workspace (R22-R30).
 *
 * Mounted inline inside WeeklyCashReviewCard when expanded, using existing
 * design tokens and keeping all business mutations strictly scoped and honest:
 *   - Staged preview + idempotent confirm for opening cash, open bills,
 *     obligations, cleared allocations, and promises.
 *   - Invoice holds visibility, partial/full receipt allocation, reasoned
 *     reversals, and promise tracking (promises never raise base cash).
 *   - Draft-only follow-up task proposals with RBAC approval/decline/cancel
 *     (external sending disabled in pilot mode).
 *   - Outcome reconciliation separating completed checks (₹0 cash) from
 *     cleared receipts and reversals.
 */
export function WeeklyCashWorkspace({
  onUpdated,
  tabRequest,
}: {
  onUpdated: () => void;
  tabRequest?: { tab: WorkspaceTab; seq: number };
}) {
  const { user } = useAuth();
  const kn = useLanguage().language === "kn";
  const activeBusinessId = user?.active_business_id ?? null;
  const queryClient = useQueryClient();
  const [tab, setTab] = useState<WorkspaceTab>(tabRequest?.tab ?? "imports");
  useEffect(() => {
    if (tabRequest) {
      setReversal(null);
      setFeedback(null);
      setTab(tabRequest.tab);
    }
  }, [tabRequest]);
  const [feedback, setFeedback] = useState<{ tone: "ok" | "err"; text: string } | null>(null);
  const [busy, setBusy] = useState(false);

  const exportRequest = React.useRef<AbortController | null>(null);
  useEffect(() => () => exportRequest.current?.abort(), [activeBusinessId]);

  // Import staging state
  const [importKind, setImportKind] = useState<CashImportKind>("OPENING_CASH");
  const [fileVersion, resetFile] = React.useReducer((v: number) => v + 1, 0);
  const [importFile, setImportFile] = useState<File | null>(null);
  const [controlTotal, setControlTotal] = useState("");
  const [preview, setPreview] = useState<CashImportPreviewResponse | null>(null);

  // Receipt allocation state
  const [receiptRef, setReceiptRef] = useState("");
  const [allocInvRef, setAllocInvRef] = useState("");
  const [receivedDate, setReceivedDate] = useState("");
  const [receiptAmt, setReceiptAmt] = useState("");
  const [alreadyInOpening, setAlreadyInOpening] = useState(false);
  const [reversal, setReversal] = useState<ReversalReview | null>(null);
  const [reverseReason, setReverseReason] = useState("");

  // Promise state
  const [promRef, setPromRef] = useState("");
  const [promInvRef, setPromInvRef] = useState("");
  const [promDate, setPromDate] = useState("");
  const [promAmt, setPromAmt] = useState("");
  const [promNote, setPromNote] = useState("");

  // Follow-up proposal state
  const [fuInvRef, setFuInvRef] = useState("");
  const [fuDraft, setFuDraft] = useState("");
  const [checkNote, setCheckNote] = useState("");

  useEffect(() => {
    const resetLocalState = () => {
      exportRequest.current?.abort();
      resetFile();
      setFeedback(null);
      setPreview(null);
      setImportFile(null);
      setControlTotal("");
      setReceiptRef("");
      setReverseReason("");
      setReversal(null);
      setPromRef("");
      setPromNote("");
      setPromInvRef("");
      setPromAmt("");
      setPromDate("");
      setAllocInvRef("");
      setReceiptAmt("");
      setReceivedDate("");
      setAlreadyInOpening(false);
      setFuDraft("");
      setFuInvRef("");
      setCheckNote("");
    };
    window.addEventListener("ursbiz:business-changed", resetLocalState);
    return () => window.removeEventListener("ursbiz:business-changed", resetLocalState);
  }, []);

  const invoicesQ = useQuery({
    queryKey: queryKeys.weeklyCashInvoices(activeBusinessId),
    queryFn: () => weeklyCashService.listInvoices(),
    enabled: Boolean(user) && (tab === "invoices" || tab === "followups"),
  });
  const obligationsQ = useQuery({
    queryKey: queryKeys.weeklyCashObligations(activeBusinessId),
    queryFn: () => weeklyCashService.listObligations(),
    enabled: Boolean(user) && tab === "imports",
  });
  const allocsQ = useQuery({
    queryKey: queryKeys.weeklyCashAllocations(activeBusinessId),
    queryFn: () => weeklyCashService.listAllocations(),
    enabled: Boolean(user) && tab === "invoices",
  });
  const followUpsQ = useQuery({
    queryKey: queryKeys.weeklyCashFollowUps(activeBusinessId),
    queryFn: () => weeklyCashService.listFollowUps(),
    enabled: Boolean(user) && tab === "followups",
  });
  const outcomesQ = useQuery({
    queryKey: queryKeys.weeklyCashOutcomes(activeBusinessId),
    queryFn: () => weeklyCashService.getOutcomes(),
    enabled: Boolean(user) && tab === "outcomes",
  });
  const handoverQ = useQuery({
    queryKey: queryKeys.weeklyCashHandover(activeBusinessId),
    queryFn: () => weeklyCashService.getHandoverDiff(undefined, activeBusinessId),
    enabled: activeBusinessId != null && Boolean(user) && tab === "outcomes",
  });

  const downloadHandover = async () => {
    if (activeBusinessId == null) return;
    exportRequest.current?.abort();
    const request = new AbortController();
    exportRequest.current = request;
    try {
      await weeklyCashService.downloadHandoverCsv(undefined, activeBusinessId, request.signal);
    } catch {
      if (!request.signal.aborted) {
        setFeedback({ tone: "err", text: kn
          ? "ವರದಿಯನ್ನು ಡೌನ್‌ಲೋಡ್ ಮಾಡಲು ಸಾಧ್ಯವಾಗಲಿಲ್ಲ. ಆಯ್ದ ವ್ಯವಹಾರವನ್ನು ಪರಿಶೀಲಿಸಿ ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ."
          : "Could not download the report. Check the selected business and try again." });
      }
    }
  };

  const refreshAll = async () => {
    await Promise.all([
      queryClient.invalidateQueries({ queryKey: ["weekly-cash-insights", activeBusinessId] }),
      queryClient.invalidateQueries({ queryKey: ["weekly-cash-plan", activeBusinessId] }),
      queryClient.invalidateQueries({ queryKey: ["business-actions", activeBusinessId] }),
      queryClient.invalidateQueries({ queryKey: ["weekly-cash-centre", activeBusinessId] }),
      queryClient.invalidateQueries({ queryKey: ["weekly-cash-daily-brief", activeBusinessId] }),
      queryClient.invalidateQueries({ queryKey: ["weekly-import-summary", activeBusinessId] }),
      queryClient.invalidateQueries({ queryKey: ["weekly-cash-trust", activeBusinessId] }),
      queryClient.invalidateQueries({ queryKey: queryKeys.weeklyCashReview(activeBusinessId) }),
      queryClient.invalidateQueries({ queryKey: queryKeys.weeklyCashInvoices(activeBusinessId) }),
      queryClient.invalidateQueries({ queryKey: queryKeys.weeklyCashObligations(activeBusinessId) }),
      queryClient.invalidateQueries({ queryKey: queryKeys.weeklyCashAllocations(activeBusinessId) }),
      queryClient.invalidateQueries({ queryKey: queryKeys.weeklyCashFollowUps(activeBusinessId) }),
      queryClient.invalidateQueries({ queryKey: queryKeys.weeklyCashOutcomes(activeBusinessId) }),
      queryClient.invalidateQueries({ queryKey: queryKeys.weeklyCashHandover(activeBusinessId) }),
    ]);
    await queryClient.refetchQueries({ queryKey: queryKeys.weeklyCashAllocations(activeBusinessId) });
    onUpdated();
  };

  const runAction = async (fn: () => Promise<string>) => {
    setBusy(true);
    setFeedback(null);
    try {
      const msg = await fn();
      await refreshAll();
      setFeedback({ tone: "ok", text: msg });
    } catch (err) {
      await queryClient.invalidateQueries({ queryKey: ["weekly-cash-trust", activeBusinessId] });
      await queryClient.invalidateQueries({ queryKey: queryKeys.weeklyCashInvoices(activeBusinessId) });
      await queryClient.invalidateQueries({ queryKey: queryKeys.weeklyCashAllocations(activeBusinessId) });
      setFeedback({
        tone: "err",
        text: err instanceof Error ? err.message : "Operation failed.",
      });
    } finally {
      setBusy(false);
    }
  };

  const chooseKind = (kind: CashImportKind) => {
    if (kind === importKind || busy) return;
    setImportKind(kind);
    setImportFile(null);
    setPreview(null);
    setControlTotal("");
    setFeedback(null);
    resetFile();
  };

  const handlePreview = async () => {
    if (!importFile) return;
    await runAction(async () => {
      const res = await weeklyCashService.previewImport(importKind, importFile, controlTotal, activeBusinessId);
      setPreview(res);
      if (res.issues.length) throw new Error("Preview blocked. Review " + res.issues.length + " issue(s) below. No rows posted.");
      return `Preview staged: Batch #${res.batch_id} (${res.row_count} rows, computed ${formatInr(res.computed_total_inr)}, ${res.issues.length} issue(s)). Confirm to post.`;
    });
  };

  const handleConfirmImport = async () => {
    if (!preview) return;
    await runAction(async () => {
      const res = await weeklyCashService.confirmImport(
        preview.batch_id,
        preview.version,
        `ui-batch-${preview.batch_id}-v${preview.version}`
      );
      setPreview(null);
      setImportFile(null);
      resetFile();
      setControlTotal("");
      if (res.status === "NO_CHANGE") return "Already recorded. No balances changed.";
      return `Confirmed ${res.kind} batch #${res.batch_id} (${res.row_count} rows, ${formatInr(res.computed_total_inr)}).`;
    });
  };

  const tabs: Array<{ id: WorkspaceTab; label: string; icon: React.ReactNode }> = [
    { id: "imports", label: kn ? "ಆಮದುಗಳು" : "Imports", icon: <FileSpreadsheet className="size-3.5" /> },
    { id: "quality", label: kn ? "ದಾಖಲೆ ಪರಿಶೀಲನೆ" : "Data Quality", icon: <ShieldCheck className="size-3.5" /> },
    { id: "invoices", label: kn ? "ಬಿಲ್ ಮತ್ತು ರಸೀದಿಗಳು" : "Invoices & Receipts", icon: <ReceiptIndianRupee className="size-3.5" /> },
    { id: "actions", label: kn ? "ಕಾರ್ಯ ಕೇಂದ್ರ" : "Action Centre", icon: <ClipboardCheck className="size-3.5" /> },
    { id: "insights", label: kn ? "ವಾರದ ವಿಶ್ಲೇಷಣೆ" : "Weekly Insights", icon: <ClipboardCheck className="size-3.5" /> },
    { id: "simulate", label: kn ? "ನಗದು ಲೆಕ್ಕ" : "Cash Simulator", icon: <ClipboardCheck className="size-3.5" /> },
    { id: "expenses", label: kn ? "ವೆಚ್ಚ ಯೋಜನೆ" : "Suppliers & Expenses", icon: <ClipboardCheck className="size-3.5" /> },
    { id: "followups", label: kn ? "ಅನುಸರಣೆ ಮತ್ತು ಅನುಮೋದನೆ" : "Follow-Ups & Approvals", icon: <ShieldAlert className="size-3.5" /> },
    { id: "trust", label: kn ? "ವಿಶ್ವಾಸ ಕೇಂದ್ರ" : "Trust Centre", icon: <ShieldCheck className="size-3.5" /> },
    { id: "outcomes", label: kn ? "ಫಲಿತಾಂಶಗಳು" : "Outcomes", icon: <ClipboardCheck className="size-3.5" /> },
  ];

  return (
    <div
      className="mt-4 space-y-4 rounded-xl border border-border bg-background/80 p-4 text-xs"
      data-testid="weekly-cash-workspace"
    >
      <div className="flex flex-wrap gap-1.5 border-b border-border pb-2.5" role="tablist" aria-label="Cash workspace tabs">
        {tabs.map((t) => (
          <button
            key={t.id}
            type="button"
            role="tab"
            aria-selected={tab === t.id}
            onClick={() => {
              setReversal(null);
              setTab(t.id);
              setFeedback(null);
            }}
            className={`inline-flex min-h-[36px] items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-medium transition-colors ${
              tab === t.id
                ? "bg-primary text-primary-foreground"
                : "bg-secondary/60 text-muted-foreground hover:text-foreground"
            }`}
          >
            {t.icon}
            {t.label}
          </button>
        ))}
      </div>

      {feedback && (
        <div
          role="status"
          data-testid="weekly-cash-feedback"
          className={`flex items-start gap-2 rounded-lg border p-2.5 text-xs ${
            feedback.tone === "ok"
              ? "border-emerald-500/40 bg-emerald-500/10 text-emerald-700 dark:text-emerald-300"
              : "border-rose-500/40 bg-rose-500/10 text-rose-700 dark:text-rose-300"
          }`}
        >
          {feedback.tone === "ok" ? (
            <CheckCircle2 className="mt-0.5 size-4 shrink-0" />
          ) : (
            <AlertTriangle className="mt-0.5 size-4 shrink-0" />
          )}
          <span>{feedback.text}</span>
        </div>
      )}

      {tab === "trust" && (activeBusinessId ? (
        <CashTrustCentre key={activeBusinessId} businessId={activeBusinessId} busy={busy} runAction={runAction} />
      ) : <p>{kn ? "ನಗದು ದಾಖಲೆಗಳನ್ನು ಪರಿಶೀಲಿಸಲು ಸಕ್ರಿಯ ವ್ಯಾಪಾರ ಆಯ್ಕೆಮಾಡಿ." : "Select an active business to review cash records."}</p>)}

      {/* ---------------- TAB 1: STAGED IMPORTS ---------------- */}
      {tab === "actions" && activeBusinessId != null && (
        <BusinessActions key={activeBusinessId} businessId={activeBusinessId} busy={busy}
          followLocked={Boolean(fuDraft || checkNote)}
          promiseLocked={Boolean(promRef || promNote || promDate || promAmt)}
          open={(mode, ref, text) => {
            setFeedback(null);
            setReversal(null);
            if (mode === "promise") setPromInvRef(ref);
            if (mode === "draft" || mode === "check") {
              setFuInvRef(ref);
              setFuDraft(text ?? "");
            }
            setTab(mode === "promise" || mode === "hold" ? "invoices" : "followups");
            const target = {promise: "action-promise", check: "action-check", draft: "action-wording",
              review: "action-approvals", hold: "action-invoices"}[mode];
            requestAnimationFrame(() => document.getElementById(target)?.focus());
          }} />
      )}

      {tab === "insights" && activeBusinessId != null && (
        <WeeklyInsightsPanel key={activeBusinessId} businessId={activeBusinessId}
          navigate={(next) => { setFeedback(null); setTab(next); }} />
      )}
      {tab === "quality" && activeBusinessId != null && (
        <CashQualityCentre key={activeBusinessId} businessId={activeBusinessId} kn={kn}
          locked={busy || Boolean(importFile || preview || controlTotal)}
          go={(target,kind)=>{
            if(kind){
              if(busy || importFile || preview || controlTotal) return;
              chooseKind(kind);
            }
            setFeedback(null);
            setTab(target);
          }} />
      )}
      {tab === "simulate" && activeBusinessId != null && <CashSimulator key={activeBusinessId} businessId={activeBusinessId} />}
      {tab === "expenses" && activeBusinessId != null && <ExpensePlanner key={activeBusinessId} businessId={activeBusinessId} />}

      {tab === "imports" && (
        <div className="space-y-4">
          {activeBusinessId && (
            <CashImportGuide businessId={activeBusinessId} selected={importKind} onSelect={chooseKind} busy={busy} />
          )}
          <p className="text-muted-foreground">
            {kn
              ? "UTF-8 CSV ಅಥವಾ ಒಂದೇ ಶೀಟ್ XLSX ಫೈಲ್ ಅಪ್‌ಲೋಡ್ ಮಾಡಿ. ಆರಂಭಿಕ ನಗದು, ಗ್ರಾಹಕರ ಬಿಲ್‌ಗಳು, ಪಾವತಿಗಳು (ವೇತನ ಒಟ್ಟು ಮಾತ್ರ — ವೈಯಕ್ತಿಕ ಮಾಹಿತಿ ಬೇಡ), ರಸೀದಿ ಹಂಚಿಕೆಗಳು ಮತ್ತು ಭರವಸೆಗಳಿಗೆ ಪ್ರತ್ಯೇಕ ಫೈಲ್ ಬಳಸಿ. ಒಂದೇ ಹೆಸರಿನ ಗ್ರಾಹಕರಿಗೆ buyer_id ನೀಡಿ. ಪ್ರತಿ ಆಮದಿಗೆ ಮುನ್ನೋಟ → ದೃಢೀಕರಣ ಅಗತ್ಯ."
              : "Upload a UTF-8 CSV or a single-sheet XLSX with values only. Use separate files for opening cash, open customer bills, obligations (payroll totals only — no staff PII), cleared allocations, and promises. For new customer bills, include a consistent buyer_id to distinguish buyers with the same name. Every import requires Preview → Confirm."}
          </p>
          <a className="inline-block font-medium text-primary underline underline-offset-4" download
            href={`/templates/cash/${importKind.toLowerCase()}.csv`}>
            {kn ? "ಈ ಆಮದಿಗೆ ಖಾಲಿ CSV ಮಾದರಿ ಡೌನ್‌ಲೋಡ್ ಮಾಡಿ" : "Download blank CSV template for this import"}
          </a>
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-4">
            <label className="space-y-1">
              <span className="text-[11px] font-medium text-muted-foreground">{kn ? "ಆಮದು ಪ್ರಕಾರ" : "Import Type"}</span>
              <select
                aria-label="Cash import type"
                value={importKind}
                disabled={busy}
                onChange={(e) => chooseKind(e.target.value as CashImportKind)}
                className="h-9 w-full rounded-md border border-input bg-background px-2.5 text-xs text-foreground"
              >
                <option value="OPENING_CASH">{kn ? "ಆರಂಭಿಕ ನಗದು ಬಾಕಿ" : "Opening Cash Balance"}</option>
                <option value="OPEN_BILLS">{kn ? "ತೆರೆದ ಗ್ರಾಹಕರ ಬಿಲ್‌ಗಳು" : "Open Customer Bills"}</option>
                <option value="OBLIGATIONS">{kn ? "ದೃಢಪಡಿಸಿದ ಪಾವತಿಗಳು" : "Confirmed Obligations"}</option>
                <option value="CLEARED_ALLOCATIONS">{kn ? "ಜಮೆಯಾದ ರಸೀದಿ ಹಂಚಿಕೆಗಳು" : "Cleared Allocations"}</option>
                <option value="PROMISES">{kn ? "ಪಾವತಿ ಭರವಸೆಗಳು" : "Payment Promises"}</option>
              </select>
            </label>
            <label className="space-y-1">
              <span className="text-[11px] font-medium text-muted-foreground">{kn ? "CSV ಅಥವಾ XLSX ಫೈಲ್" : "CSV or XLSX file"}</span>
              <Input
                key={fileVersion}
                disabled={busy}
                type="file"
                accept=".csv,.xlsx,text/csv,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                aria-label="Cash import CSV file"
                onChange={(e) => {
                  setImportFile(e.target.files?.[0] ?? null);
                  setPreview(null);
                }}
                className="h-9 text-xs"
              />
            </label>
            <label className="space-y-1">
              <span className="text-[11px] font-medium text-muted-foreground">{kn ? "ನಿಯಂತ್ರಣ ಮೊತ್ತ (INR, ಐಚ್ಛಿಕ)" : "Control Total (INR, optional)"}</span>
              <Input
                disabled={busy}
                value={controlTotal}
                onChange={(e) => { setControlTotal(e.target.value); setPreview(null); }}
                placeholder={kn ? "ಉದಾ. 92000.00" : "e.g. 92000.00"}
                className="h-9 text-xs"
              />
            </label>
            <div className="flex flex-wrap items-end gap-2">
              <Button
                type="button"
                size="sm"
                disabled={!importFile || busy}
                onClick={() => void handlePreview()}
                className="h-9"
              >
                <Upload className="mr-1.5 size-3.5" /> {kn ? "ಮುನ್ನೋಟ" : "Preview"}
              </Button>
              {(importFile || preview || controlTotal) && (
                <Button type="button" size="sm" variant="outline" disabled={busy} onClick={()=>{
                  setImportFile(null);
                  setPreview(null);
                  setControlTotal("");
                  setFeedback(null);
                  resetFile();
                }}>{kn ? "ಆಯ್ಕೆ ತೆರವುಗೊಳಿಸಿ" : "Clear selection"}</Button>
              )}
              {preview && (
                <Button
                  type="button"
                  size="sm"
                  variant="secondary"
                  disabled={busy || preview.issues.length > 0}
                  onClick={() => void handleConfirmImport()}
                  className="h-9"
                >
                  {kn ? "ಆಮದು ದೃಢೀಕರಿಸಿ" : "Confirm Import"}
                </Button>
              )}
            </div>
          </div>

          {preview && (
            <div className="rounded-lg border border-border bg-secondary/30 p-3 space-y-2">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="font-semibold text-foreground">
                  {kn ? "ಹಂತದ ಬ್ಯಾಚ್" : "Staged Batch"} #{preview.batch_id} • {preview.kind} ({preview.row_count} {kn ? "ಸಾಲುಗಳು" : "rows"})
                </span>
                <span className="font-mono text-foreground">
                  {kn ? "ಲೆಕ್ಕದ ಮೊತ್ತ" : "Computed"}: {formatInr(preview.computed_total_inr)}
                </span>
              </div>
              {preview.issues.length > 0 && (
                <>
                  <ImportHelp key={preview.batch_id} issues={preview.issues} kn={kn} />
                  {preview.issues.some(iss=>iss.code==="OPENING_CONFLICT") &&
                    <button type="button" className="font-medium underline"
                      onClick={() => { setTab("trust"); setFeedback(null); }}>{kn ? "ವಿಶ್ವಾಸ ಕೇಂದ್ರ ತೆರೆಯಿರಿ" : "Open Trust Centre"}</button>}
                </>
              )}
            </div>
          )}

          {obligationsQ.data && obligationsQ.data.obligations.length > 0 && (
            <div>
              <h4 className="mb-1.5 font-semibold text-foreground">{kn ? "ದಾಖಲೆಯಲ್ಲಿರುವ ದೃಢಪಡಿಸಿದ ಪಾವತಿಗಳು" : "Confirmed Obligations on Record"}</h4>
              <div className="overflow-x-auto rounded-lg border border-border">
                <table className="w-full text-left text-xs">
                  <thead className="bg-secondary/40 text-muted-foreground">
                    <tr>
                      <th className="p-2">{kn ? "ಉಲ್ಲೇಖ" : "Ref"}</th>
                      <th className="p-2">{kn ? "ವಿವರ" : "Description"}</th>
                      <th className="p-2">{kn ? "ದಿನಾಂಕ" : "Due Date"}</th>
                      <th className="p-2 text-right">{kn ? "ಮೊತ್ತ" : "Amount"}</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-border/50">
                    {obligationsQ.data.obligations.map((o, idx) => (
                      <tr key={idx}>
                        <td className="p-2 font-mono">{String(o.obligation_ref)}</td>
                        <td className="p-2">{String(o.description)}</td>
                        <td className="p-2">{String(o.due_date)}</td>
                        <td className="p-2 text-right font-mono">{formatInr(String(o.amount_inr))}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </div>
      )}

      {/* ---------------- TAB 2: INVOICES, HOLDS, RECEIPTS & PROMISES ---------------- */}
      {tab === "invoices" && (
        <div id="action-invoices" tabIndex={-1} className="space-y-4">
          <div className="overflow-x-auto rounded-lg border border-border">
            <table className="w-full text-left text-xs">
              <thead className="hidden bg-secondary/40 text-muted-foreground sm:table-header-group">
                <tr>
                  <th className="p-2">{kn ? "ಬಿಲ್ / ಖರೀದಿದಾರ" : "Invoice / Buyer"}</th>
                  <th className="hidden p-2 sm:table-cell">{kn ? "ದಿನಾಂಕ" : "Due"}</th>
                  <th className="hidden p-2 text-right md:table-cell">{kn ? "ಒಟ್ಟು" : "Gross"}</th>
                  <th className="hidden p-2 text-right md:table-cell">{kn ? "ಪಾವತಿ" : "Paid"}</th>
                  <th className="p-2 text-right">{kn ? "ಬಾಕಿ" : "Open"}</th>
                  <th className="p-2">{kn ? "ಸ್ಥಿತಿ" : "Review State"}</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border/50">
                {(invoicesQ.data?.invoices ?? []).map((inv) => (
                  <tr
                    key={inv.id}
                    role="row"
                    className="grid grid-cols-[minmax(0,1fr)_auto] gap-x-3 gap-y-1.5 p-2.5 sm:table-row sm:p-0"
                  >
                    <td role="cell" className="min-w-0 sm:p-2 sm:align-top">
                      <div className="break-words font-mono font-medium text-foreground sm:whitespace-nowrap">{inv.invoice_ref}</div>
                      {(inv.customer_name || inv.buyer_code) && (
                        <div className="mt-0.5 flex flex-wrap items-baseline gap-x-1 gap-y-0.5 break-words text-[11px] text-muted-foreground">
                          {inv.customer_name && <span>{inv.customer_name}</span>}
                          {inv.customer_name && inv.buyer_code && <span aria-hidden="true">·</span>}
                          {inv.buyer_code && <span className="break-all font-mono text-[10px] sm:font-sans sm:text-[11px]">{inv.buyer_code}</span>}
                        </div>
                      )}
                      <div className="mt-0.5 text-[10px] text-muted-foreground sm:hidden">{inv.due_date}</div>
                    </td>
                    <td className="hidden p-2 align-top whitespace-nowrap sm:table-cell">{inv.due_date}</td>
                    <td className="hidden p-2 align-top text-right font-mono whitespace-nowrap md:table-cell">{formatInr(inv.gross_inr)}</td>
                    <td className="hidden p-2 align-top text-right font-mono whitespace-nowrap md:table-cell">{formatInr(inv.paid_inr)}</td>
                    <td role="cell" className="min-w-0 text-right font-mono sm:p-2 sm:align-top sm:whitespace-nowrap">
                      <div className="whitespace-nowrap font-semibold text-foreground">{formatInr(inv.outstanding_inr)}</div>
                      <div className="mt-0.5 flex flex-wrap justify-end gap-x-1 text-[10px] text-muted-foreground md:hidden">
                        <span>{formatInr(inv.paid_inr)}</span>
                        <span>/ {formatInr(inv.gross_inr)}</span>
                      </div>
                    </td>
                    <td
                      role="cell"
                      className="col-span-2 min-w-0 border-t border-border/40 pt-1.5 sm:col-span-1 sm:border-t-0 sm:p-2 sm:align-top"
                    >
                      <div className="flex flex-wrap items-center gap-x-2 gap-y-1 sm:block">
                        <Badge
                          variant={["DISPUTED", "PAID_CLAIM_UNMATCHED", "RECENTLY_CORRECTED"].includes(inv.review_state) ? "destructive" : "secondary"}
                          className="max-w-full whitespace-normal break-words px-2 py-0.5 text-[10px] leading-tight sm:whitespace-nowrap"
                        >
                          {inv.review_state}
                        </Badge>
                        {inv.hold_reason && (
                          <div className="min-w-0 break-words text-[11px] text-muted-foreground sm:mt-1">{inv.hold_reason}</div>
                        )}
                      </div>
                    </td>
                  </tr>
                ))}
                {(invoicesQ.data?.invoices ?? []).length === 0 && (
                  <tr className="block sm:table-row">
                    <td colSpan={6} className="block p-4 text-center text-muted-foreground sm:table-cell">
                      {kn ? "ಸಕ್ರಿಯ ವ್ಯಾಪಾರಕ್ಕೆ ಇನ್ನೂ ಯಾವುದೇ ತೆರೆದ ಬಿಲ್ ಆಮದು ಮಾಡಿಲ್ಲ." : "No open bills imported for the active business yet."}
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>

          {invoicesQ.isError && <p role="alert">{kn ? "ಬಿಲ್‌ಗಳು ಲೋಡ್ ಆಗಲಿಲ್ಲ. ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಲು ಕಾರ್ಯಸ್ಥಳ ತೆರೆಯಿರಿ." : "Invoices could not be loaded. Reopen the workspace to retry."}</p>}
          {invoicesQ.data && <CashReviewActions key={activeBusinessId} {...invoicesQ.data} busy={busy} runAction={runAction} />}

          <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
            {/* Allocate Receipt */}
            <div className="space-y-2.5 rounded-lg border border-border bg-secondary/20 p-3">
              <h4 className="font-semibold text-foreground">{kn ? "ಜಮೆಯಾದ ರಸೀದಿ ಹಂಚಿಕೆ ದಾಖಲಿಸಿ" : "Record Cleared Receipt Allocation"}</h4>
              <div className="grid grid-cols-2 gap-2">
                <Input aria-label="Receipt ref" placeholder={kn ? "ರಸೀದಿ ಉಲ್ಲೇಖ (ಉದಾ. R-10)" : "Receipt Ref (e.g. R-10)"} value={receiptRef} onChange={(e) => setReceiptRef(e.target.value)} className="h-8 text-xs" />
                <Input aria-label="Allocation invoice ref" placeholder={kn ? "ಬಿಲ್ ಉಲ್ಲೇಖ (ಉದಾ. A-101)" : "Invoice Ref (e.g. A-101)"} value={allocInvRef} onChange={(e) => setAllocInvRef(e.target.value)} className="h-8 text-xs" />
                <Input aria-label="Receipt date" type="date" value={receivedDate} onChange={(e) => setReceivedDate(e.target.value)} className="h-8 text-xs" />
                <Input aria-label="Receipt amount INR" placeholder={kn ? "ಮೊತ್ತ INR" : "Amount INR"} value={receiptAmt} onChange={(e) => setReceiptAmt(e.target.value)} className="h-8 text-xs" />
              </div>
              <label className="flex items-center gap-2 text-[11px] text-muted-foreground">
                <input
                  type="checkbox"
                  checked={alreadyInOpening}
                  onChange={(e) => setAlreadyInOpening(e.target.checked)}
                />
                {kn
                  ? "ಆರಂಭಿಕ ನಗದಿನಲ್ಲಿ ಈಗಾಗಲೇ ಸೇರಿದೆ (ನಗದನ್ನು ಮತ್ತೆ ಸೇರಿಸಬೇಡಿ)"
                  : "Already included in confirmed opening balance (do not add cash again)"}
              </label>
              <Button
                type="button"
                size="sm"
                disabled={busy || !receiptRef.trim() || !allocInvRef.trim() || !receiptAmt.trim() || !receivedDate || !invoicesQ.data?.can_allocate}
                onClick={() =>
                  void runAction(async () => {
                    const res = await weeklyCashService.allocateReceipt(
                      {
                        receipt_ref: receiptRef.trim(),
                        invoice_ref: allocInvRef.trim(),
                        received_date: receivedDate,
                        receipt_amount_inr: receiptAmt.trim(),
                        allocated_amount_inr: receiptAmt.trim(),
                        already_in_opening_balance: alreadyInOpening,
                      },
                      `ui-alloc-${encodeURIComponent(receiptRef.trim())}:${encodeURIComponent(allocInvRef.trim())}`
                    );
                    setReceiptRef("");
                    setReceiptAmt("");
                    setAlreadyInOpening(false);
                    return `${res.idempotent_replay ? "Already recorded" : "Recorded"} for ${allocInvRef.trim()}. Invoice open ${formatInr(String(res.invoice_outstanding_inr))}. Unallocated credit ${formatInr(String(res.payment_unallocated_inr))}.`;
                  })
                }
              >
                {kn ? "ರಸೀದಿ ಹಂಚಿ" : "Allocate Receipt"}
              </Button>
            </div>

            {/* Record Promise */}
            <div className="space-y-2.5 rounded-lg border border-border bg-secondary/20 p-3">
              <h4 className="font-semibold text-foreground">{kn ? "ಪಾವತಿ ಭರವಸೆ ದಾಖಲಿಸಿ (ನಗದಿಗೆ ಸೇರಿಸುವುದಿಲ್ಲ)" : "Log Payment Promise (Excluded from Base Cash)"}</h4>
              <div className="grid grid-cols-2 gap-2">
                <Input id="action-promise" aria-label="Promise ref" placeholder={kn ? "ಭರವಸೆ ಉಲ್ಲೇಖ (ಉದಾ. P-02)" : "Promise Ref (e.g. P-02)"} value={promRef} onChange={(e) => setPromRef(e.target.value)} className="h-8 text-xs" />
                <Input aria-label="Promise invoice ref" placeholder={kn ? "ಬಿಲ್ ಉಲ್ಲೇಖ" : "Invoice Ref"} value={promInvRef} onChange={(e) => setPromInvRef(e.target.value)} className="h-8 text-xs" />
                <Input aria-label="Promised date" type="date" value={promDate} onChange={(e) => setPromDate(e.target.value)} className="h-8 text-xs" />
                <Input aria-label="Promised amount INR" placeholder={kn ? "ಮೊತ್ತ INR" : "Amount INR"} value={promAmt} onChange={(e) => setPromAmt(e.target.value)} className="h-8 text-xs" />
              </div>
              <Input aria-label="Promise note" placeholder={kn ? "ಆಧಾರ ಟಿಪ್ಪಣಿ (ಫೋನ್/ಇಮೇಲ್ ಸಾರಾಂಶ)" : "Evidence note (phone/email summary)"} value={promNote} onChange={(e) => setPromNote(e.target.value)} className="h-8 text-xs" />
              <Button
                type="button"
                size="sm"
                variant="outline"
                disabled={busy || !promRef.trim() || !promInvRef.trim() || !promDate || !promAmt.trim() || !invoicesQ.data?.can_allocate}
                onClick={() =>
                  void runAction(async () => {
                    await weeklyCashService.recordPromise({
                      promise_ref: promRef.trim(),
                      invoice_ref: promInvRef.trim(),
                      promised_date: promDate,
                      promised_amount_inr: promAmt.trim(),
                      evidence_note: promNote.trim(),
                    });
                    setPromRef(""); setPromNote(""); setPromAmt(""); setPromDate(""); setPromInvRef("");
                    return "Promise logged separately. Base cash was NOT increased.";
                  })
                }
              >
                {kn ? "ಭರವಸೆ ದಾಖಲಿಸಿ" : "Log Promise"}
              </Button>
            </div>
          </div>

          {allocsQ.data?.payments.some(p => p.status === "SETTLED" && isPositiveInr(p.unallocated_inr)) && (
            <section className="space-y-2 rounded-lg border border-border bg-secondary/20 p-3" aria-label={kn ? "ಹಂಚದ ಗ್ರಾಹಕರ ಕ್ರೆಡಿಟ್" : "Unallocated customer credit"}>
              <h4 className="font-semibold text-foreground">{kn ? "ಹಂಚದ ಗ್ರಾಹಕರ ಕ್ರೆಡಿಟ್" : "Unallocated customer credit"}</h4>
              <p className="text-muted-foreground">
                {kn
                  ? "ಈ ರಸೀದಿಗಳಲ್ಲಿ ಹಂಚಲು ಹಣ ಬಾಕಿ ಇದೆ. ತಿದ್ದುಪಡಿ ಮಾಡುವ ಮೊದಲು ಬಿಲ್ ಪರಿಶೀಲಿಸಿ. ಇದೇ ಪಾವತಿಯನ್ನು ಹೊಸ ರಸೀದಿಯಾಗಿ ನಮೂದಿಸಬೇಡಿ."
                  : "These receipts have money left to apply. Check the invoice before making a correction. Do not enter the same payment as a new receipt."}
              </p>
              <ul className="divide-y divide-border">
                {allocsQ.data.payments.filter(p => p.status === "SETTLED" && isPositiveInr(p.unallocated_inr)).map(p =>
                  <li key={p.receipt_ref} className="flex flex-wrap justify-between gap-2 py-1.5">
                    <span className="break-all">{p.receipt_ref} · {p.payment_date}</span>
                    <span className="font-mono">{formatInr(p.unallocated_inr)} {kn ? "ಉಳಿದಿದೆ (ಒಟ್ಟು " + formatInr(p.amount_inr) + ")" : `of ${formatInr(p.amount_inr)} remaining`}</span>
                  </li>
                )}
              </ul>
            </section>
          )}

          {activeBusinessId && <CorrectionInbox key={"inbox-"+activeBusinessId} business={activeBusinessId} allocations={allocsQ.data?.allocations ?? []} />}
          {reversal && activeBusinessId === reversal.businessId && (
            <AllocationReversalReview
              review={reversal}
              busy={busy}
              onCancel={() => setReversal(null)}
              onConfirm={(snapshot) => {
                const { allocation, businessId, reason } = reversal;
                setReversal(null);
                void runAction(async () => {
                  const result = await weeklyCashService.reverseAllocation(
                    { allocation_id: allocation.allocation_id, business_id: businessId,
                      expected_allocated_inr: allocation.allocated_inr, expected_snapshot: snapshot, reason },
                    "ui-rev-" + allocation.allocation_id
                  );
                  setReverseReason("");
                  if (result.already_reversed) return "This allocation was already reversed. No further changes.";
                  return "Reversed allocation #" + allocation.allocation_id + ". The amount returned to customer credit. No refund was issued.";
                });
              }}
            />
          )}

          {allocsQ.data && allocsQ.data.allocations.length > 0 && (
            <div className="space-y-2">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h4 className="font-semibold text-foreground">{kn ? "ದಾಖಲಾದ ಹಂಚಿಕೆಗಳು" : "Recorded Allocations"}</h4>
                <Input
                  aria-label="Reversal reason"
                  placeholder={kn ? "ರದ್ದು ಕಾರಣ (3+ ಅಕ್ಷರಗಳು)" : "Reversal reason (3+ characters)"}
                  value={reverseReason}
                  onChange={(e) => setReverseReason(e.target.value)}
                  className="h-7 w-56 text-xs"
                />
              </div>
              <div className="overflow-x-auto rounded-lg border border-border">
                <table className="w-full text-left text-xs">
                  <thead className="bg-secondary/40 text-muted-foreground">
                    <tr>
                      <th className="p-2">{kn ? "ರಸೀದಿ" : "Receipt"}</th>
                      <th className="p-2">{kn ? "ಬಿಲ್" : "Invoice"}</th>
                      <th className="p-2 text-right">{kn ? "ಮೊತ್ತ" : "Amount"}</th>
                      <th className="p-2">{kn ? "ಸ್ಥಿತಿ" : "Status"}</th>
                      <th className="p-2 text-right">{kn ? "ಕ್ರಮ" : "Action"}</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-border/50">
                    {allocsQ.data.allocations.map((a) => (
                      <tr key={a.allocation_id}>
                        <td className="p-2 font-mono">{a.receipt_ref}</td>
                        <td className="p-2 font-mono">{a.invoice_ref}</td>
                        <td className="p-2 text-right font-mono">{formatInr(a.allocated_inr)}</td>
                        <td className="p-2">{a.status}</td>
                        <td className="p-2 text-right">
                          {a.status === "ALLOCATED" && (
                            <Button
                              type="button"
                              size="sm"
                              variant="ghost"
                              aria-haspopup="dialog"
                              disabled={busy || reverseReason.trim().length < 3 || !invoicesQ.data?.can_allocate || !activeBusinessId}
                              onClick={() => {
                                if (activeBusinessId) setReversal({
                                  businessId: activeBusinessId, allocation: a, reason: reverseReason.trim(),
                                });
                              }}
                              className="h-7 text-xs text-rose-500"
                            >
                              <RotateCcw className="mr-1 size-3" /> {kn ? "ರದ್ದುಮಾಡಿ" : "Reverse"}
                            </Button>
                          )}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </div>
      )}

      {/* ---------------- TAB 3: FOLLOW-UPS & APPROVALS ---------------- */}
      {tab === "followups" && (
        <div className="space-y-4">
          {activeBusinessId != null && (
            <FollowUpCentre key={activeBusinessId} businessId={activeBusinessId}
              locked={busy || Boolean(fuDraft.trim() || checkNote.trim())}
              selectInvoice={(ref) => {
                setFuInvRef(ref);
                document.getElementById("cash-followup-ref")?.focus();
              }} />
          )}
          <div className="rounded-lg border border-amber-500/30 bg-amber-500/10 p-2.5 text-[11px] text-amber-700 dark:text-amber-300">
            {kn ? (
              <><strong>ಪೈಲಟ್ ಮೋಡ್:</strong> ಬಾಹ್ಯ ಸಂದೇಶ (WhatsApp/SMS/ಇಮೇಲ್) ನಿಷ್ಕ್ರಿಯವಾಗಿದೆ. ಅನುಸರಣೆಗಳು ಆಂತರಿಕ ಕರಡು ಪರಿಶೀಲನೆ ಮಾತ್ರ; ತಡೆಹಿಡಿದ ಬಿಲ್‌ಗಳನ್ನು (DISPUTED / PAID_CLAIM_UNMATCHED) ನಿರ್ಬಂಧಿಸಲಾಗಿದೆ.</>
            ) : (
              <><strong>Pilot Mode:</strong> External buyer messaging (WhatsApp/SMS/email) is disabled. Follow-ups create internal draft reviews only, and held invoices (DISPUTED / PAID_CLAIM_UNMATCHED) are blocked.</>
            )}
          </div>

          <div className="grid grid-cols-1 gap-3 lg:grid-cols-2">
            <div className="space-y-2 rounded-lg border border-border bg-secondary/20 p-3">
              <h4 className="font-semibold text-foreground">{kn ? "ಕರಡು ಅನುಸರಣೆ ಕಾರ್ಯ ಪ್ರಸ್ತಾಪಿಸಿ" : "Propose Draft Follow-Up Task"}</h4>
              <Input id="cash-followup-ref" aria-label="Follow-up invoice ref" placeholder={kn ? "ಬಿಲ್ ಉಲ್ಲೇಖ (ಉದಾ. A-101)" : "Invoice Ref (e.g. A-101)"} value={fuInvRef} onChange={(e) => setFuInvRef(e.target.value)} className="h-8 text-xs" />
              <Input id="action-wording" aria-label="Follow-up draft wording" value={fuDraft} onChange={(e) => setFuDraft(e.target.value)} className="h-8 text-xs" />
              <Button
                type="button"
                size="sm"
                disabled={busy || !fuInvRef.trim() || !fuDraft.trim()}
                onClick={() =>
                  void runAction(async () => {
                    const res = await weeklyCashService.proposeFollowUp({
                      invoice_ref: fuInvRef.trim(),
                      draft_message: fuDraft.trim(),
                    });
                    setFuDraft("");
                    return `Proposed draft-only approval #${res.approval_id} for ${res.invoice_ref} (task #${res.task_id}). External sending remains disabled.`;
                  })
                }
              >
                {kn ? "ಆಂತರಿಕ ಪರಿಶೀಲನೆ ಪ್ರಸ್ತಾಪಿಸಿ" : "Propose Internal Review"}
              </Button>
            </div>

            <div className="space-y-2 rounded-lg border border-border bg-secondary/20 p-3">
              <h4 className="font-semibold text-foreground">{kn ? "ಪೂರ್ಣಗೊಂಡ ಪರಿಶೀಲನೆ ದಾಖಲಿಸಿ (₹0 ಹೊಸ ನಗದು)" : "Log Completed Check (₹0 New Cash)"}</h4>
              <Input id="action-check" aria-label="Completed check note" value={checkNote} onChange={(e) => setCheckNote(e.target.value)} className="h-8 text-xs" />
              <Button
                type="button"
                size="sm"
                variant="outline"
                disabled={busy || !fuInvRef.trim()}
                onClick={() =>
                  void runAction(async () => {
                    const res = await weeklyCashService.logCompletedCheck({
                      invoice_ref: fuInvRef.trim(),
                      note: checkNote.trim(),
                    });
                    setCheckNote("");
                    return `Logged completed check for ${res.invoice_ref}. Cash collected recorded: ₹${res.cash_collected_inr}.`;
                  })
                }
              >
                {kn ? "ಪೂರ್ಣಗೊಂಡ ಪರಿಶೀಲನೆ ದಾಖಲಿಸಿ" : "Log Completed Check"}
              </Button>
            </div>
          </div>

          <div className="space-y-2">
            <h4 id="action-approvals" tabIndex={-1} className="font-semibold text-foreground">
              {kn ? "ಅನುಸರಣೆ ಅನುಮೋದನೆ ಪಟ್ಟಿ (ನಿಮ್ಮ ಪಾತ್ರ:" : "Follow-Up Approvals Queue (Your Role:"} {followUpsQ.data?.user_role ?? "—"})
            </h4>
            {followUpsQ.data?.user_role &&
              !["owner", "administrator", "manager"].includes(followUpsQ.data.user_role.toLowerCase()) && (
                <p
                  data-testid="approval-role-notice"
                  className="rounded-lg border border-amber-500/30 bg-amber-500/10 px-2.5 py-1.5 text-[11px] text-amber-700 dark:text-amber-300"
                >
                  {kn ? (
                    <>ಓದಲು ಮಾತ್ರ ಅನುಮತಿ: <strong>{followUpsQ.data.user_role}</strong> ಪಾತ್ರ ಕರಡು ಪ್ರಸ್ತಾಪಿಸಬಹುದು, ಆದರೆ ಮಾಲೀಕ, ನಿರ್ವಾಹಕ ಅಥವಾ ವ್ಯವಸ್ಥಾಪಕರು ಮಾತ್ರ ಅನುಮೋದಿಸಬಹುದು.</>
                  ) : (
                    <>Read-only approval permissions: role <strong>{followUpsQ.data.user_role}</strong> can inspect and propose drafts, but only Owner, Administrator, or Manager can approve or decline financial follow-ups.</>
                  )}
                </p>
              )}
            <div className="space-y-2">
              {(followUpsQ.data?.follow_ups ?? []).map((f) => (
                <div
                  key={f.approval_id}
                  className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-border bg-card p-3"
                >
                  <div className="space-y-0.5">
                    <div className="flex items-center gap-2 font-medium text-foreground">
                      <span>#{f.approval_id} • {f.invoice_ref || "—"}</span>
                      <Badge variant="secondary" className="text-[10px]">{f.status}</Badge>
                    </div>
                    <p className="text-[11px] text-muted-foreground">{f.draft_message}</p>
                    {f.decision_notes && (
                      <p className="text-[11px] text-amber-600 dark:text-amber-400">{f.decision_notes}</p>
                    )}
                  </div>
                  {f.status === "PENDING" && (
                    <div className="flex items-center gap-1.5">
                      <Button
                        type="button"
                        size="sm"
                        disabled={busy}
                        onClick={() =>
                          void runAction(async () => {
                            const res = await weeklyCashService.transitionFollowUp(f.approval_id, {
                              action: "approve",
                              reason: "Approved draft wording only",
                            });
                            return `Approval #${res.approval_id} → ${res.status} (external sent: ${String(res.external_sent)}).`;
                          })
                        }
                        className="h-7 text-xs"
                      >
                        {kn ? "ಕರಡು ಅನುಮೋದಿಸಿ" : "Approve Draft"}
                      </Button>
                      <Button
                        type="button"
                        size="sm"
                        variant="outline"
                        disabled={busy}
                        onClick={() =>
                          void runAction(async () => {
                            const res = await weeklyCashService.transitionFollowUp(f.approval_id, {
                              action: "decline",
                              reason: "Declined in review",
                            });
                            return `Approval #${res.approval_id} → ${res.status}.`;
                          })
                        }
                        className="h-7 text-xs"
                      >
                        {kn ? "ತಿರಸ್ಕರಿಸಿ" : "Decline"}
                      </Button>
                    </div>
                  )}
                </div>
              ))}
              {(followUpsQ.data?.follow_ups ?? []).length === 0 && (
                <p className="text-muted-foreground">{kn ? "ಇನ್ನೂ ಯಾವುದೇ ಅನುಮೋದನೆ ವಿನಂತಿಗಳಿಲ್ಲ." : "No follow-up approval requests yet."}</p>
              )}
            </div>
          </div>
        </div>
      )}

      {/* ---------------- TAB 4: OUTCOMES RECONCILIATION & HANDOVER DIFF (R36) ---------------- */}
      {tab === "outcomes" && !outcomesQ.data && (
        <p role="status">
          {outcomesQ.isError
            ? (kn ? "ಫಲಿತಾಂಶಗಳು ಲೋಡ್ ಆಗಲಿಲ್ಲ. ಮತ್ತೆ ನವೀಕರಿಸಿ." : "Could not load outcomes. Refresh to try again.")
            : (kn ? "ಫಲಿತಾಂಶಗಳು ಲೋಡ್ ಆಗುತ್ತಿವೆ…" : "Loading outcomes…")}
        </p>
      )}
      {tab === "outcomes" && outcomesQ.data && (
        <div className="space-y-4">
          <div className="grid grid-cols-2 gap-3">
            <div className="rounded-lg border border-border bg-secondary/30 p-3">
              <div className="text-[11px] text-muted-foreground">{kn ? "ಪೂರ್ಣಗೊಂಡ ಪರಿಶೀಲನೆಗಳು" : "Completed Checks"}</div>
              <div className="mt-1 text-lg font-bold text-foreground">{outcomesQ.data.completed_checks_count}</div>
              <div className="text-[10px] text-muted-foreground">{kn ? "ಯಾವಾಗಲೂ ₹0 ನಗದು" : "Always ₹0 cash"}</div>
            </div>
            <div className="rounded-lg border border-border bg-secondary/30 p-3">
              <div className="text-[11px] text-muted-foreground">{kn ? "ಭರವಸೆ ಈಡೇರಿಕೆ ಪ್ರಮಾಣ" : "Promises Kept Rate"}</div>
              <div className="mt-1 text-lg font-bold text-foreground">
                {outcomesQ.data.promise_kept_rate_pct !== null
                  ? `${outcomesQ.data.promise_kept_rate_pct}%`
                  : (kn ? "ಲಭ್ಯವಿಲ್ಲ" : "Unavailable")}
              </div>
              <div className="text-[10px] text-muted-foreground">{outcomesQ.data.promise_kept_rate_status}</div>
            </div>
          </div>

          <section aria-label={kn ? "ರಸೀದಿ ಬಾಕಿಗಳು" : "Receipt balances"} className="space-y-2">
            <h4 className="font-semibold">{kn ? "ರಸೀದಿ ಬಾಕಿಗಳು" : "Receipt balances"}</h4>
            <p className="text-xs text-muted-foreground">
              {kn
                ? "ಎಲ್ಲ ದಿನಾಂಕಗಳಲ್ಲಿ ಹಂಚಿಕೆ ಇತಿಹಾಸವಿರುವ ಜಮೆಯಾದ ರಸೀದಿಗಳು. ವಿಭಜಿತ ರಸೀದಿಗಳನ್ನು ಒಮ್ಮೆ ಮಾತ್ರ ಎಣಿಸಲಾಗಿದೆ."
                : "Settled receipts with allocation history in this workspace, across all dates. Split receipts count once. Each total is the amount still applied plus customer credit."}
            </p>
            {outcomesQ.isError || !outcomesQ.data.receipt_breakdown ? (
              <p role="alert">{kn ? "ರಸೀದಿ ಬಾಕಿ ಲಭ್ಯವಿಲ್ಲ. ಮತ್ತೆ ನವೀಕರಿಸಿ." : "Receipt balances unavailable. Refresh after updating the server."}</p>
            ) : outcomesQ.data.receipt_breakdown.review_count > 0 ? (
              <div role="alert" className="rounded-lg border border-border bg-secondary/20 p-3">
                <p className="font-semibold">{kn ? "ಪರಿಶೀಲನೆ ಬೇಕಿರುವ ರಸೀದಿಗಳು" : "Receipts needing review"}: {outcomesQ.data.receipt_breakdown.review_count}</p>
                <p>{kn ? "ಕೆಲವು ಹಂಚಿಕೆಗಳು ರಸೀದಿಗೆ ಹೊಂದಿಕೆಯಾಗುತ್ತಿಲ್ಲ. ಒಟ್ಟು ಮೊತ್ತ ಮರೆಮಾಡಲಾಗಿದೆ." : "Some allocations do not match the recorded receipts. Totals are hidden."}</p>
                <p className="mt-1 break-words">
                  {kn ? "ಕೆಳಗಿನ ಉಲ್ಲೇಖಗಳನ್ನು ಬಿಲ್ ಮತ್ತು ರಸೀದಿಗಳಲ್ಲಿ ಪರಿಶೀಲಿಸಿ" : "Check the references below in Invoices & Receipts"}{outcomesQ.data.receipt_breakdown.review_count > 5 ? (kn ? " (ಮೊದಲ ಐದು)" : " (first five)") : ""}{" "}
                  <span className="mt-1 block break-all font-mono">{outcomesQ.data.receipt_breakdown.review_refs.join(", ")}</span>
                </p>
              </div>
            ) : (
              <>
                <ReceiptBalances kn={kn} group={outcomesQ.data.receipt_breakdown.new} />
                {outcomesQ.data.receipt_breakdown.opening.receipt_count > 0 && (
                  <ReceiptBalances kn={kn} group={outcomesQ.data.receipt_breakdown.opening} opening />
                )}
              </>
            )}
          </section>
          {handoverQ.data && (
            <div className="rounded-lg border border-border bg-secondary/20 p-3 text-xs space-y-2" data-testid="weekly-handover-diff-panel">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <span className="font-semibold text-foreground">{kn ? "ವಾರದ ಹಸ್ತಾಂತರ ವ್ಯತ್ಯಾಸ (AI ಇಲ್ಲ)" : "Weekly Handover Diff (AI-Free)"}</span>
                  <p className="text-[11px] text-muted-foreground">{handoverQ.data.message}</p>
                </div>
                <Button
                  type="button"
                  size="sm"
                  variant="outline"
                  onClick={() => void downloadHandover()}
                  className="h-7 text-xs"
                >
                  {kn ? "ಹಸ್ತಾಂತರ CSV ಡೌನ್‌ಲೋಡ್ ಮಾಡಿ" : "Download Handover CSV"}
                </Button>
              </div>
              <div className="text-[11px] text-muted-foreground">
                {kn ? "ಸಮನ್ವಯಗೊಂಡ ಆರಂಭಿಕ" : "Reconciled opening"}: {formatInr(handoverQ.data.reconciled_dashboard_summary.opening)} •{" "}
                {kn ? "ಮೊದಲ ಕೊರತೆ" : "First gap"}:{" "}
                {handoverQ.data.reconciled_dashboard_summary.first_gap
                  ? `${formatInr(handoverQ.data.reconciled_dashboard_summary.first_gap.amount)} ${kn ? "ದಿನಾಂಕ" : "on"} ${handoverQ.data.reconciled_dashboard_summary.first_gap.day}`
                  : (kn ? "ಯಾವುದೂ ಇಲ್ಲ" : "None")}{" "}
                • {kn ? "ಸಕ್ರಿಯ ತಡೆಗಳು" : "Active holds"}: {handoverQ.data.active_holds.join(", ") || (kn ? "ಯಾವುದೂ ಇಲ್ಲ" : "None")} • {kn ? "AI ಬಳಕೆ" : "AI used"}: {String(handoverQ.data.ai_used)}
              </div>
              {handoverQ.data.changed_entries.length > 0 && (
                <div className="overflow-x-auto">
                  <table className="w-full min-w-[420px] text-left text-[11px]">
                    <thead className="text-muted-foreground">
                      <tr>
                        <th className="py-1 pr-2">{kn ? "ಉಲ್ಲೇಖ" : "Ref"}</th>
                        <th className="py-1 pr-2">{kn ? "ಬದಲಾವಣೆ" : "Change"}</th>
                        <th className="py-1 pr-2 text-right">{kn ? "ಹಿಂದಿನ" : "Prior"}</th>
                        <th className="py-1 pr-2 text-right">{kn ? "ಇತ್ತೀಚಿನ" : "Latest"}</th>
                        <th className="py-1 text-right">{kn ? "ವ್ಯತ್ಯಾಸ" : "Delta"}</th>
                      </tr>
                    </thead>
                    <tbody>
                      {handoverQ.data.changed_entries.map((c) => (
                        <tr key={`${c.kind}-${c.ref}`} className="border-t border-border/40">
                          <td className="py-1 pr-2 font-mono">{c.ref}</td>
                          <td className="py-1 pr-2">{c.change_type}</td>
                          <td className="py-1 pr-2 text-right font-mono">{formatInr(c.prior_inr)}</td>
                          <td className="py-1 pr-2 text-right font-mono">{formatInr(c.latest_inr)}</td>
                          <td className="py-1 text-right font-mono">{formatInr(c.delta_inr)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
