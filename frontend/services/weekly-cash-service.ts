"use client";

import { apiClient } from "./api-client";

export type CashImportKind =
  | "OPENING_CASH"
  | "OPEN_BILLS"
  | "OBLIGATIONS"
  | "CLEARED_ALLOCATIONS"
  | "PROMISES";

export interface WeeklyCashMovement {
  ref: string;
  kind: string;
  description: string;
  amount_inr: string;
}

export interface WeeklyCashDay {
  date: string;
  day_name: string;
  is_weekend: boolean;
  basis: string;
  closing_balance_inr: string;
  gap_inr: string;
  movements: WeeklyCashMovement[];
}

export interface WeeklyCashHoldDetail {
  invoice_ref: string;
  buyer_alias?: string | null;
  review_state: string;
  outstanding_inr: string;
  reason: string;
  next_step: string;
}

export interface WeeklyCashReviewResponse {
  business_id?: number;
  status: "OK" | "MISSING_OPENING_BALANCE" | "STALE_OPENING_BALANCE";
  as_of: string | null;
  opening_as_of?: string;
  forecast_start?: string;
  latest_receipt_date?: string | null;
  record_basis?: "LATEST_RECORDED";
  currency: string;
  scenario: string;
  scope: string;
  timing_basis: string;
  opening: string | null;
  opening_source_ref?: string;
  opening_includes_receipts?: string[];
  projected_close: string[] | null;
  daily_schedule: WeeklyCashDay[];
  first_gap: { day: string; amount: string } | null;
  hypothetical_invoice_balance_after?: string | null;
  known_obligations?: Array<{
    obligation_ref: string;
    description: string;
    due_date: string;
    amount_inr: string;
    state: string;
  }>;
  source_refs: string[];
  promises_excluded: string[];
  check_invoice: string | null;
  contact_holds: string[];
  contact_hold_details?: WeeklyCashHoldDetail[];
  calculation_version: string;
  is_stale?: boolean;
  opening_age_days?: number;
  reason?: string;
  disclaimer?: string;
}

export interface CashCompareResponse {
  calculation_version: string;
  ledger_mutated: boolean;
  base: WeeklyCashReviewResponse;
  scenario: WeeklyCashReviewResponse;
}

export interface CashImportPreviewResponse {
  batch_id: number;
  kind: CashImportKind;
  filename: string;
  file_hash: string;
  row_count: number;
  computed_total_inr: string;
  control_total_inr: string | null;
  issues: Array<Record<string, unknown>>;
  version: number;
  status: string;
}

export interface CashInvoiceItem {
  id: number;
  invoice_ref: string;
  customer_name: string | null;
  buyer_code?: string | null;
  gross_inr: string;
  paid_inr: string;
  outstanding_inr: string;
  status: string;
  invoice_date: string;
  due_date: string;
  review_state: string;
  hold_reason: string | null;
  next_step: string | null;
  review_version: number;
}

export interface CashAllocationItem {
  allocation_id: number;
  receipt_ref: string;
  invoice_ref: string;
  allocated_inr: string;
  status: string;
  allocated_at: string | null;
}

export interface CashFollowUpItem {
  approval_id: number;
  task_id: number | null;
  title: string;
  invoice_ref: string | null;
  draft_message: string;
  source_version: number | null;
  outstanding_inr: string | null;
  status: string;
  version: number;
  decision_notes: string | null;
  external_sending_enabled: boolean;
  created_at: string | null;
}

export interface ReceiptGroup {
  receipt_count: number;
  received_inr: string;
  applied_inr: string;
  reversed_inr: string;
  net_applied_inr: string;
  credit_inr: string;
}

export interface CashOutcomesResponse {
  receipt_breakdown?: {
    new: ReceiptGroup;
    opening: ReceiptGroup;
    review_count: number;
    review_refs: string[];
    recorded_new_cash_inr: string;
  };
  completed_checks_count: number;
  receipt_cash_inr: string;
  net_applied_inr: string;
  promises_kept_count: number;
  promise_kept_rate_pct: number | null;
  promise_kept_rate_status: string;
  cleared_receipts_inr: string;
  reversals_inr: string;
  net_new_cash_inr: string;
  note?: string;
}

export interface BriefGroup {
  count: number;
  total_inr: string;
  items: { ref: string; due_date: string; amount_inr: string }[];
}

export interface DailyBriefResponse {
  business_id: number;
  as_of: string;
  zone: "Asia/Kolkata";
  opening_status: "current" | "stale" | "future" | "missing";
  opening_date: string | null;
  closing_inr: string | null;
  first_gap: { day: string; amount: string } | null;
  payments: BriefGroup;
  invoices: BriefGroup;
  review: BriefGroup;
}

export type ActionKind = "CHECK_COMPLETED" | "ASSIGNED" | "PROMISE_RECORDED";
export type ActionRow = FollowUpRow & { queue: "hold" | "verify" | "pending" | "check" | "done" | "wait" };

export interface FollowUpRow {
  id: number;
  ref: string;
  buyer_code: string | null;
  due: string;
  days_late: number;
  balance: string;
  group: "check" | "hold" | "promise" | "pending" | "later";
  review: string | null;
  pending: number | null;
  promise: string | null;
  checked: string | null;
}

export interface PlanBill {
  id: number; ref: string; due: string; amount: string; supplier: string | null;
  duplicate: boolean; mismatch: boolean;
}
export interface PlanRow extends PlanBill {
  label: string; bill: string | null;
  category: "rent" | "tax" | "utilities" | "payroll" | "supplier" | "other";
}
export interface ExpensePlan {
  business_id: number; days: string[]; closes: string[] | null;
  opening_status: "missing" | "future" | "stale" | "review" | "current";
  rows: PlanRow[]; unlinked: PlanBill[];
}

export interface WeeklyInsights {
  business_id: number;
  language: "en" | "kn";
  as_of: string;
  period: string;
  previous: string;
  sections: {
    key: string;
    title: string;
    value: string;
    detail: string;
    evidence: string[];
    action: string | null;
    target: "expenses" | "followups" | "imports" | "invoices" | null;
  }[];
}

export interface ReversalImpact {
  snapshot: string;
  invoice_before: string;
  invoice_after: string;
  credit_before: string;
  credit_after: string;
  receipt_total: string;
  invoice_ref: string;
  receipt_ref: string;
}

export const weeklyCashService = {
  async reversalPreview(payload: { allocation_id: number; business_id: number; expected_allocated_inr: string }): Promise<ReversalImpact> {
    return apiClient.post("/api/v1/finance/receipts/reversal-preview", payload);
  },

  async insights(businessId: number, language: "en" | "kn") {
    return apiClient.get<WeeklyInsights>("/api/v1/finance/weekly-insights", {
      query: { business_id: businessId, language },
    });
  },

  async expensePlan(businessId: number) {
    return apiClient.get<ExpensePlan>("/api/v1/finance/expense-plan", { query: { business_id: businessId } });
  },

  async businessActions(businessId: number, page: number, tab: string, search: string, signal: AbortSignal) {
    return apiClient.get<{
      business_id: number; as_of: string; since: string; rows: ActionRow[];
      total: number; page: number; page_size: number; counts: Record<string, number>;
      current: Record<ActionKind, number>; previous: Record<ActionKind, number>;
      history: { date: string; kind: ActionKind; ref: string }[];
    }>("/api/v1/finance/business-actions", {
      signal, query: { business_id: businessId, page, page_size: 8, tab, search: search || undefined },
    });
  },

  async followUpCentre(businessId: number) {
    return apiClient.get<{ business_id: number; as_of: string; rows: FollowUpRow[] }>(
      "/api/v1/finance/follow-ups/centre", { query: { business_id: businessId } }
    );
  },

  async dailyBrief(businessId: number) {
    return apiClient.get<DailyBriefResponse>("/api/v1/finance/daily-brief", {
      query: { business_id: businessId },
    });
  },

  async importSummary(businessId: number) {
    return apiClient.get<{ business_id: number; imports: Partial<Record<CashImportKind, number>> }>(
      "/api/v1/finance/imports/summary", { query: { business_id: businessId } }
    );
  },

  async getWeeklyReview(asOf?: string, horizonDays = 7, businessId?: number | null): Promise<WeeklyCashReviewResponse> {
    const query: Record<string, string | number> = { horizon_days: horizonDays };
    if (asOf) query.as_of = asOf;
    if (businessId != null) query.business_id = businessId;
    return apiClient.get<WeeklyCashReviewResponse>("/api/v1/finance/weekly-review", { query });
  },

  async compareScenario(payload: {
    as_of_local?: string;
    horizon_days?: number;
    invoice_ref?: string;
    receipt_on?: string;
    amount_inr: string;
  }): Promise<CashCompareResponse> {
    return apiClient.post<CashCompareResponse>("/api/v1/finance/weekly-review/compare", payload);
  },

  async previewImport(
    kind: CashImportKind,
    file: File,
    controlTotalInr?: string,
    businessId?: number | null
  ): Promise<CashImportPreviewResponse> {
    const form = new FormData();
    form.append("kind", kind);
    if (businessId) form.append("business_id", String(businessId));
    form.append("file", file);
    if (controlTotalInr && controlTotalInr.trim()) {
      form.append("control_total_inr", controlTotalInr.trim());
    }
    const resp = await fetch("/api/v1/finance/imports/preview", {
      method: "POST",
      body: form,
      credentials: "include",
    });
    const text = await resp.text();
    let parsed: unknown = null;
    try {
      parsed = text ? JSON.parse(text) : null;
    } catch {
      parsed = text;
    }
    if (!resp.ok) {
      const msg =
        parsed && typeof parsed === "object" && "detail" in parsed
          ? String((parsed as { detail: unknown }).detail)
          : `Import preview failed (${resp.status})`;
      throw new Error(msg);
    }
    return parsed as CashImportPreviewResponse;
  },

  async confirmImport(
    batchId: number,
    expectedVersion: number,
    idempotencyKey?: string
  ): Promise<{ batch_id: number; kind: string; status: string; row_count: number; computed_total_inr: string; version: number }> {
    const headers: Record<string, string> = {};
    if (idempotencyKey) headers["Idempotency-Key"] = idempotencyKey;
    return apiClient.post(
      "/api/v1/finance/imports/confirm",
      { batch_id: batchId, expected_version: expectedVersion },
      { headers }
    );
  },

  async listImports(): Promise<{ batches: Array<Record<string, unknown>> }> {
    return apiClient.get("/api/v1/finance/imports");
  },

  async listInvoices(): Promise<{ invoices: CashInvoiceItem[]; can_review: boolean; can_allocate: boolean }> {
    return apiClient.get("/api/v1/finance/invoices");
  },

  async listObligations(): Promise<{ obligations: Array<Record<string, unknown>> }> {
    return apiClient.get("/api/v1/finance/obligations");
  },

  async listAllocations(): Promise<{
    allocations: CashAllocationItem[];
    payments: Array<{
      receipt_ref: string;
      amount_inr: string;
      payment_date: string;
      unallocated_inr: string;
      status: string;
    }>;
    events: Array<Record<string, unknown>>;
  }> {
    return apiClient.get("/api/v1/finance/allocations");
  },

  async allocateReceipt(
    payload: {
      receipt_ref: string;
      invoice_ref: string;
      received_date: string;
      receipt_amount_inr: string;
      allocated_amount_inr: string;
      already_in_opening_balance?: boolean;
      reason?: string;
    },
    idempotencyKey?: string
  ): Promise<Record<string, unknown>> {
    const headers: Record<string, string> = {};
    if (idempotencyKey) headers["Idempotency-Key"] = idempotencyKey;
    return apiClient.post("/api/v1/finance/receipts/allocate", payload, { headers });
  },

  async splitReceipt(payload: {
    receipt_ref: string;
    received_date: string;
    receipt_amount_inr: string;
    already_in_opening_balance: boolean;
    lines: Array<{ invoice_ref: string; amount_inr: string }>;
  }, key: string): Promise<{ receipt_ref: string; total_inr: string; idempotent_replay: boolean }> {
    return apiClient.post("/api/v1/finance/receipts/split", payload, { headers: { "Idempotency-Key": key } });
  },

  async updateReview(payload: {
    invoice_ref: string;
    state: string;
    reason: string;
    expected_version: number;
  }): Promise<{ invoice_ref: string; review_state: string; contact_held: boolean }> {
    return apiClient.post("/api/v1/finance/invoices/review", payload);
  },

  async reverseAllocation(
    payload: { allocation_id: number; reason: string; reversal_date?: string; business_id: number; expected_allocated_inr: string; expected_snapshot?: string },
    idempotencyKey?: string
  ): Promise<Record<string, unknown>> {
    const headers: Record<string, string> = {};
    if (idempotencyKey) headers["Idempotency-Key"] = idempotencyKey;
    return apiClient.post("/api/v1/finance/receipts/reverse", payload, { headers });
  },

  async recordPromise(payload: {
    promise_ref: string;
    invoice_ref: string;
    promised_date: string;
    promised_amount_inr: string;
    status?: string;
    evidence_note?: string;
  }): Promise<Record<string, unknown>> {
    return apiClient.post("/api/v1/finance/promises", payload);
  },

  async listHolds(): Promise<{
    review_states: Array<Record<string, unknown>>;
    promises: Array<Record<string, unknown>>;
    obligations_count: number;
  }> {
    return apiClient.get("/api/v1/finance/holds");
  },

  async listFollowUps(): Promise<{
    follow_ups: CashFollowUpItem[];
    user_role: string;
    pilot_sending_disabled: boolean;
  }> {
    return apiClient.get("/api/v1/finance/follow-ups");
  },

  async proposeFollowUp(payload: {
    invoice_ref: string;
    draft_message: string;
    assignee_user_id?: number;
  }): Promise<{ approval_id: number; task_id: number; invoice_ref: string; status: string; external_sending_enabled: boolean }> {
    return apiClient.post("/api/v1/finance/follow-ups/propose", payload);
  },

  async transitionFollowUp(
    approvalId: number,
    payload: { action: "approve" | "decline" | "cancel"; reason?: string }
  ): Promise<{ approval_id: number; status: string; external_sent: boolean; pilot_sending_disabled: boolean }> {
    return apiClient.post(`/api/v1/finance/follow-ups/${approvalId}/transition`, payload);
  },

  async logCompletedCheck(payload: {
    invoice_ref: string;
    note?: string;
    event_date?: string;
  }): Promise<{ recorded: boolean; cash_collected_inr: string; invoice_ref: string }> {
    return apiClient.post("/api/v1/finance/outcomes/check-completed", payload);
  },

  async getOutcomes(): Promise<CashOutcomesResponse> {
    return apiClient.get("/api/v1/finance/outcomes");
  },

  async getHandoverDiff(asOfLocal?: string, businessId?: number | null): Promise<{
    has_comparison: boolean;
    message: string;
    ai_used: boolean;
    changed_entries: Array<{ kind: string; ref: string; change_type: string; prior_inr: string | null; latest_inr: string | null; delta_inr: string }>;
    overdue_balances: Array<{ invoice_ref: string; due_date: string | null; outstanding_inr: string; review_state: string }>;
    active_holds: string[];
    reconciled_dashboard_summary: { opening: string | null; first_gap: { day: string; amount: string } | null; as_of: string | null };
  }> {
    const query: Record<string, string> = { format: "json" };
    if (businessId != null) query.business_id = String(businessId);
    if (asOfLocal) query.as_of_local = asOfLocal;
    return apiClient.get("/api/v1/finance/weekly-review/handover", { query });
  },

  async downloadHandoverCsv(asOfLocal?: string, businessId?: number, signal?: AbortSignal): Promise<void> {
    const params = new URLSearchParams({ format: "csv" });
    if (businessId != null) params.set("business_id", String(businessId));
    if (asOfLocal) params.set("as_of_local", asOfLocal);
    const resp = await fetch(`/api/v1/finance/weekly-review/handover?${params.toString()}`, {
      credentials: "include",
      cache: "no-store",
      signal,
    });
    if (!resp.ok) throw new Error(`Handover CSV download failed (${resp.status})`);
    const blob = await resp.blob();
    if (signal?.aborted) return;
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "weekly_handover_diff.csv";
    a.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  },
};
