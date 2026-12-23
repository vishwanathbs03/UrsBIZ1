import { apiClient } from "./api-client";
import type { WeeklyCashReviewResponse } from "./weekly-cash-service";

export type ReviewAction = "APPROVED" | "DECLINED" | "WITHDRAWN";
export type Change = {
  id: number;
  action: string;
  reason: string | null;
  ref: string;
  actor: number | null;
  mine?: boolean;
  when: string;
  before?: string | null;
  after?: string | null;
  request_id?: number | null;
};
type Point = { ref: string; day: string; inr: string };
export type TrustOverview = {
  business_id: number;
  version: number;
  can_request: boolean;
  can_review: boolean;
  owner: boolean;
  can_download: boolean;
  opening_id: number | null;
  closed_through: string | null;
  pending: Change[];
  history: Change[];
  week: WeeklyCashReviewResponse;
  cleared_receipts: Point[];
  next_bills: Point[];
  checks: {
    invoice_count: number;
    receipt_count: number;
    alias_only: number;
    unallocated: string;
    issue_count: number;
    issues: { kind: string; ref: string }[];
  };
};
export type Comparison = {
  business_id: number;
  records: string;
  file: string;
  difference: string;
  matched: number;
  rows: {
    ref: string;
    status: string;
    file: string;
    records: string;
    record_dates: string[];
    file_dates: string[];
  }[];
};

const base = "/api/v1/finance/trust";
const control = (v: TrustOverview, reason: string) => ({
  business_id: v.business_id,
  version: v.version,
  reason: reason.trim(),
});

export const cashTrust = {
  get: (business_id: number) => apiClient.get<TrustOverview>(base, { query: { business_id } }),
  request: (v: TrustOverview, amount: string, note: string) =>
    apiClient.post(base + "/corrections", {
      ...control(v, note),
      opening_id: v.opening_id,
      previous_inr: v.week.opening,
      amount_inr: amount.trim(),
    }),
  decide: (v: TrustOverview, id: number, action: ReviewAction, note: string) =>
    apiClient.post(base + "/corrections/" + id + "/decision", { ...control(v, note), action }),
  period: (v: TrustOverview, through_date: string | null, note: string) =>
    apiClient.post(base + "/period", { ...control(v, note), through_date }),
  async compare(v: TrustOverview, file: File, start: string, end: string): Promise<Comparison> {
    const data = new FormData();
    data.append("business_id", String(v.business_id));
    data.append("start", start);
    data.append("end", end);
    data.append("file", file);
    const response = await fetch(base + "/compare", { method: "POST", credentials: "include", body: data });
    const result = await response.json().catch(() => null);
    if (!response.ok || result?.business_id !== v.business_id) {
      throw new Error(
        typeof result?.detail === "string" ? result.detail : "Check your dates and receipt file.",
      );
    }
    return result as Comparison;
  },
};
