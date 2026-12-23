"use client";

import React, { useCallback, useEffect, useState } from "react";
import { CheckCircle2, Download, RefreshCw, Send } from "lucide-react";
import { Button } from "@/components/ui/button";
import { env } from "@/lib/env";
import { apiClient, ApiError } from "@/services/api-client";

type PrivacyRequestType =
  | "data_access"
  | "data_export"
  | "correction"
  | "data_withdrawal"
  | "account_deletion"
  | "support";

interface PrivacyRequestRow {
  request_id: number;
  request_type: string;
  title: string;
  reason: string;
  resolution_note: string | null;
  action_taken?: string | null;
  outcome?: string | null;
  automated_action_verified?: boolean;
  proof_scope?: string;
  status: string;
  automated_purge_executed: boolean;
  legal_review_pending: boolean;
  created_at: string | null;
}

type PrivacyActionTaken =
  | "export_provided"
  | "correction_applied"
  | "access_revoked"
  | "deferred_retention"
  | "support_answered"
  | "no_action_needed"
  | "manual_review_logged";

type PrivacyOutcome =
  | "completed_manually"
  | "partially_fulfilled_audit_retained"
  | "retained_pending_counsel"
  | "denied"
  | "audit_retained_manual_only";

interface PrivacyRequestsResponse {
  business_id: number;
  role: string;
  can_resolve: boolean;
  legal_review_status: string;
  requests: PrivacyRequestRow[];
}

export function PrivacyDataControls() {
  const [reason, setReason] = useState("");
  const [requestType, setRequestType] = useState<PrivacyRequestType>("data_access");
  const [statusMsg, setStatusMsg] = useState<{ tone: "ok" | "err"; text: string } | null>(null);
  const [busy, setBusy] = useState(false);
  const [requests, setRequests] = useState<PrivacyRequestRow[]>([]);
  const [canResolve, setCanResolve] = useState(false);
  const [roleLabel, setRoleLabel] = useState<string | null>(null);
  const [resolutionNotes, setResolutionNotes] = useState<Record<number, string>>({});
  const [resolutionActions, setResolutionActions] = useState<Record<number, PrivacyActionTaken>>({});
  const [resolutionOutcomes, setResolutionOutcomes] = useState<Record<number, PrivacyOutcome>>({});

  const loadRequests = useCallback(async () => {
    try {
      const data = await apiClient.get<PrivacyRequestsResponse>("/api/v1/privacy/withdrawal-requests");
      setRequests(data.requests || []);
      setCanResolve(Boolean(data.can_resolve));
      setRoleLabel(data.role || null);
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) {
        setRequests([]);
        setCanResolve(false);
        setRoleLabel(null);
      }
    }
  }, []);

  useEffect(() => {
    void loadRequests();
    const onSwitch = () => {
      setStatusMsg(null);
      void loadRequests();
    };
    window.addEventListener("ursbiz:business-changed", onSwitch);
    return () => window.removeEventListener("ursbiz:business-changed", onSwitch);
  }, [loadRequests]);

  const handleExport = async () => {
    setBusy(true);
    setStatusMsg(null);
    try {
      const base = env.apiBaseUrl.replace(/\/+$/, "");
      const resp = await fetch(`${base}/api/v1/privacy/export`, { credentials: "include" });
      if (!resp.ok) {
        const body = await resp.text();
        setStatusMsg({ tone: "err", text: `Export unavailable (${resp.status}): ${body.slice(0, 160)}` });
        return;
      }
      const blob = await resp.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = "ursbiz_active_business_export.json";
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      setTimeout(() => URL.revokeObjectURL(url), 1000);
      setStatusMsg({
        tone: "ok",
        text: "Exported active business JSON (secrets, tokens, and unassigned legacy chats excluded).",
      });
    } catch {
      setStatusMsg({ tone: "err", text: "Sign in with an active business to export data." });
    } finally {
      setBusy(false);
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (reason.trim().length < 5) {
      setStatusMsg({ tone: "err", text: "Please enter at least 5 characters describing your request." });
      return;
    }
    setBusy(true);
    setStatusMsg(null);
    try {
      const data = await apiClient.post<{ request_id: number; status: string }>(
        "/api/v1/privacy/withdrawal-requests",
        { request_type: requestType, reason: reason.trim() },
      );
      setReason("");
      setStatusMsg({
        tone: "ok",
        text: `Logged request #${data.request_id} (${data.status}). Automated purge was NOT executed; append-only audit logs are retained pending legal/manual review.`,
      });
      await loadRequests();
    } catch (err) {
      const msg = err instanceof ApiError ? `Request failed (${err.status}): ${err.message}` : "Unable to submit request. Confirm you are signed in with an active business.";
      setStatusMsg({ tone: "err", text: msg });
    } finally {
      setBusy(false);
    }
  };

  const handleResolve = async (requestId: number) => {
    const note = (resolutionNotes[requestId] || "").trim();
    if (note.length < 5) {
      setStatusMsg({ tone: "err", text: "Enter a resolution note of at least 5 characters." });
      return;
    }
    setBusy(true);
    setStatusMsg(null);
    try {
      const data = await apiClient.post<{ request_id: number; status: string; action_taken?: string; outcome?: string }>(
        `/api/v1/privacy/withdrawal-requests/${requestId}/resolve`,
        {
          resolution_note: note,
          action_taken: resolutionActions[requestId] || "manual_review_logged",
          outcome: resolutionOutcomes[requestId] || "audit_retained_manual_only",
        },
      );
      setResolutionNotes((prev) => ({ ...prev, [requestId]: "" }));
      setStatusMsg({
        tone: "ok",
        text: `Logged resolution for request #${data.request_id} (${data.status}; action=${data.action_taken || "manual_review_logged"}, outcome=${data.outcome || "audit_retained_manual_only"}). Marking resolved alone does not prove automated export, correction, withdrawal, or deletion.`,
      });
      await loadRequests();
    } catch (err) {
      const msg = err instanceof ApiError ? `Resolution failed (${err.status}): ${err.message}` : "Could not resolve request.";
      setStatusMsg({ tone: "err", text: msg });
    } finally {
      setBusy(false);
    }
  };

  return (
    <section className="space-y-5 rounded-xl border border-border bg-card p-5" data-testid="privacy-data-controls">
      <div className="space-y-1">
        <h2 className="text-base font-semibold text-foreground">Self-Serve Data Controls (Active Business)</h2>
        <p className="text-xs text-muted-foreground">
          Signed-in members can export authorized business records or log access, correction, withdrawal, deletion,
          and support requests. Appended financial audit records are never silently deleted.
          {roleLabel ? ` Active role: ${roleLabel}.` : ""}
        </p>
      </div>

      <div className="flex flex-wrap gap-3">
        <Button type="button" variant="outline" size="sm" disabled={busy} onClick={() => void handleExport()} className="gap-1.5 text-xs">
          <Download className="size-3.5" aria-hidden="true" />
          Export Active Business Data (JSON)
        </Button>
        <Button type="button" variant="ghost" size="sm" disabled={busy} onClick={() => void loadRequests()} className="gap-1.5 text-xs">
          <RefreshCw className="size-3.5" aria-hidden="true" />
          Refresh Requests
        </Button>
      </div>

      <form onSubmit={(e) => void handleSubmit(e)} className="space-y-3 border-t border-border/60 pt-4">
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
          <label className="space-y-1 text-xs">
            <span className="text-muted-foreground">Request Type</span>
            <select
              value={requestType}
              onChange={(e) => setRequestType(e.target.value as PrivacyRequestType)}
              className="h-9 w-full rounded-md border border-border bg-background px-2 text-xs text-foreground"
            >
              <option value="data_access">Data Access</option>
              <option value="data_export">Data Export</option>
              <option value="correction">Record Correction</option>
              <option value="data_withdrawal">Data Withdrawal</option>
              <option value="account_deletion">Account Deletion</option>
              <option value="support">Support Inquiry</option>
            </select>
          </label>
          <label className="space-y-1 text-xs sm:col-span-2">
            <span className="text-muted-foreground">Reason / Scope</span>
            <input
              type="text"
              value={reason}
              onChange={(e) => setReason(e.target.value)}
              placeholder="Describe the access, export, correction, withdrawal, or support request"
              className="h-9 w-full rounded-md border border-border bg-background px-3 text-xs text-foreground"
            />
          </label>
        </div>
        <Button type="submit" size="sm" disabled={busy} className="gap-1.5 text-xs">
          <Send className="size-3.5" aria-hidden="true" />
          Submit Privacy Request
        </Button>
      </form>

      {statusMsg && (
        <p
          role="status"
          data-testid="privacy-status-message"
          className={`rounded-lg border px-3 py-2 text-xs ${
            statusMsg.tone === "ok"
              ? "border-emerald-500/40 bg-emerald-500/10 text-emerald-700 dark:text-emerald-300"
              : "border-rose-500/40 bg-rose-500/10 text-rose-700 dark:text-rose-300"
          }`}
        >
          {statusMsg.text}
        </p>
      )}

      <div className="space-y-2 border-t border-border/60 pt-4">
        <h3 className="text-sm font-semibold text-foreground">Request History &amp; Resolution Status</h3>
        {requests.length === 0 ? (
          <p className="text-xs text-muted-foreground">
            No privacy or support requests logged for the active business (or sign in to view your requests).
          </p>
        ) : (
          <div className="space-y-2" data-testid="privacy-request-list">
            {requests.map((r) => (
              <div key={r.request_id} className="rounded-lg border border-border/80 bg-background/60 p-3 text-xs space-y-2">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="font-semibold text-foreground">
                    #{r.request_id} · {r.request_type}
                  </span>
                  <span
                    className={`rounded-full px-2 py-0.5 text-[10px] font-semibold ${
                      r.status === "RESOLVED_AUDIT_RETAINED"
                        ? "bg-emerald-500/15 text-emerald-700 dark:text-emerald-300"
                        : "bg-amber-500/15 text-amber-700 dark:text-amber-300"
                    }`}
                  >
                    {r.status}
                  </span>
                </div>
                <p className="text-muted-foreground break-words">
                  <strong>Original request:</strong> {r.reason}
                </p>
                {r.resolution_note && (
                  <div className="space-y-1 text-emerald-700 dark:text-emerald-300 break-words">
                    <p>{r.resolution_note}</p>
                    <p className="text-[11px] text-muted-foreground">
                      <strong>Action taken:</strong> {r.action_taken || "manual_review_logged"} ·{" "}
                      <strong>Outcome:</strong> {r.outcome || "audit_retained_manual_only"} ·{" "}
                      <span>Manual operator log only — does not by itself prove automated export, correction, withdrawal, or deletion.</span>
                    </p>
                  </div>
                )}
                {r.status !== "RESOLVED_AUDIT_RETAINED" && canResolve && (
                  <div className="flex flex-wrap items-center gap-2 pt-1">
                    <select
                      aria-label={`Action taken for request ${r.request_id}`}
                      value={resolutionActions[r.request_id] || "manual_review_logged"}
                      onChange={(e) =>
                        setResolutionActions((prev) => ({
                          ...prev,
                          [r.request_id]: e.target.value as PrivacyActionTaken,
                        }))
                      }
                      className="h-8 rounded-md border border-border bg-background px-2 text-xs text-foreground"
                    >
                      <option value="manual_review_logged">Manual review logged</option>
                      <option value="export_provided">Export provided</option>
                      <option value="correction_applied">Correction applied</option>
                      <option value="access_revoked">Access revoked</option>
                      <option value="deferred_retention">Deferred (retention hold)</option>
                      <option value="support_answered">Support answered</option>
                      <option value="no_action_needed">No action needed</option>
                    </select>
                    <select
                      aria-label={`Outcome for request ${r.request_id}`}
                      value={resolutionOutcomes[r.request_id] || "audit_retained_manual_only"}
                      onChange={(e) =>
                        setResolutionOutcomes((prev) => ({
                          ...prev,
                          [r.request_id]: e.target.value as PrivacyOutcome,
                        }))
                      }
                      className="h-8 rounded-md border border-border bg-background px-2 text-xs text-foreground"
                    >
                      <option value="audit_retained_manual_only">Audit retained (manual only)</option>
                      <option value="completed_manually">Completed manually</option>
                      <option value="partially_fulfilled_audit_retained">Partially fulfilled (audit retained)</option>
                      <option value="retained_pending_counsel">Retained pending counsel</option>
                      <option value="denied">Denied</option>
                    </select>
                    <input
                      type="text"
                      value={resolutionNotes[r.request_id] || ""}
                      onChange={(e) =>
                        setResolutionNotes((prev) => ({ ...prev, [r.request_id]: e.target.value }))
                      }
                      placeholder="Resolution note (retains original request)"
                      aria-label={`Resolution note for request ${r.request_id}`}
                      className="h-8 min-w-[200px] flex-1 rounded-md border border-border bg-background px-2.5 text-xs text-foreground"
                    />
                    <Button
                      type="button"
                      size="sm"
                      variant="outline"
                      disabled={busy}
                      onClick={() => void handleResolve(r.request_id)}
                      className="h-8 gap-1 text-xs"
                    >
                      <CheckCircle2 className="size-3.5" aria-hidden="true" />
                      Resolve (Keep Audit)
                    </Button>
                  </div>
                )}
              </div>
            ))}
          </div>
        )}
      </div>
    </section>
  );
}
